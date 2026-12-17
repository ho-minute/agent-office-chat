import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from agent_office_chat import Board
from agent_office_chat.cli import main

FAKE_ECHO = [
    sys.executable,
    "-c",
    "import sys; print('FAKE-AGENT-OUTPUT'); print(sys.argv[1])",
    "{prompt}",
]


def write_config(path: Path, agents: dict) -> None:
    path.write_text(json.dumps({"agents": agents}), encoding="utf-8")


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.config_path = root / "config.json"
        self.board_path = root / "board.json"
        write_config(
            self.config_path,
            {
                "codex": {"command": FAKE_ECHO, "role": "Implementation"},
                "claude": {"command": FAKE_ECHO, "role": "Review"},
            },
        )

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        argv = [
            "--config",
            str(self.config_path),
            "--board",
            str(self.board_path),
            *args,
        ]
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_add_list_show_status_flow(self):
        code, out, _ = self.run_cli("add", "@codex fix the parser")
        self.assertEqual(code, 0)
        self.assertIn("t-0001", out)

        code, out, _ = self.run_cli("add", "@all review the release")
        self.assertEqual(code, 0)
        self.assertIn("t-0002", out)
        self.assertIn("t-0003", out)

        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("t-000"), 3)

        code, out, _ = self.run_cli("list", "--agent", "codex", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)), 2)

        code, out, _ = self.run_cli("status", "t-0001", "doing")
        self.assertEqual(code, 0)
        self.assertIn("doing", out)

        code, out, _ = self.run_cli("show", "t-0001")
        self.assertEqual(code, 0)
        self.assertIn("fix the parser", out)

    def test_add_unknown_agent_fails_without_adding(self):
        code, _, err = self.run_cli("add", "@nobody do this")
        self.assertEqual(code, 2)
        self.assertIn("Unknown agent @nobody", err)
        self.assertEqual(Board.load(self.board_path).tasks, [])

    def test_dry_run_prints_argv_and_changes_nothing(self):
        self.run_cli("add", "@codex fix the parser")
        code, out, _ = self.run_cli("run", "t-0001", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("Dry run", out)
        self.assertIn("fix the parser", out)
        # The prompt must appear inside the printed argv JSON.
        argv_section = out.split("argv (executed directly, no shell):")[1]
        argv = json.loads(argv_section.split("prompt:")[0])
        self.assertEqual(argv[0], sys.executable)
        self.assertIn("fix the parser", argv[-1])

        task = Board.load(self.board_path).get("t-0001")
        self.assertEqual(task.status, "todo")
        self.assertIsNone(task.result)

    def test_real_run_captures_result_and_marks_done(self):
        self.run_cli("add", "@codex fix the parser")
        code, out, _ = self.run_cli("run", "t-0001")
        self.assertEqual(code, 0)
        self.assertIn("FAKE-AGENT-OUTPUT", out)

        task = Board.load(self.board_path).get("t-0001")
        self.assertEqual(task.status, "done")
        self.assertIsNotNone(task.result)
        self.assertEqual(task.result["exit_code"], 0)
        self.assertIn("FAKE-AGENT-OUTPUT", task.result["stdout"])
        self.assertIn("fix the parser", task.result["prompt"])
        self.assertIn("Implementation", task.result["prompt"])

    def test_missing_command_is_clear_error_and_task_stays_todo(self):
        write_config(
            self.config_path,
            {"codex": {"command": ["agent-office-chat-no-such-binary", "{prompt}"]}},
        )
        self.run_cli("add", "@codex fix the parser")
        code, _, err = self.run_cli("run", "t-0001")
        self.assertEqual(code, 2)
        self.assertIn("not found", err)
        task = Board.load(self.board_path).get("t-0001")
        self.assertEqual(task.status, "todo")

    def test_failing_command_moves_task_back_to_todo(self):
        write_config(
            self.config_path,
            {
                "codex": {
                    "command": [
                        sys.executable,
                        "-c",
                        "import sys; print('boom', file=sys.stderr); sys.exit(3)",
                        "{prompt}",
                    ]
                }
            },
        )
        self.run_cli("add", "@codex fix the parser")
        code, _, err = self.run_cli("run", "t-0001")
        self.assertEqual(code, 1)
        self.assertIn("exit code 3", err)
        task = Board.load(self.board_path).get("t-0001")
        self.assertEqual(task.status, "todo")
        self.assertEqual(task.result["exit_code"], 3)
        self.assertIn("boom", task.result["stderr"])

    def test_timeout_moves_task_back_to_todo(self):
        write_config(
            self.config_path,
            {
                "codex": {
                    "command": [
                        sys.executable,
                        "-c",
                        "import time; time.sleep(30)",
                        "{prompt}",
                    ]
                }
            },
        )
        self.run_cli("add", "@codex slow task")
        code, _, err = self.run_cli("run", "t-0001", "--timeout", "0.2")
        self.assertEqual(code, 1)
        self.assertIn("timed out", err)
        task = Board.load(self.board_path).get("t-0001")
        self.assertEqual(task.status, "todo")
        self.assertTrue(task.result["timed_out"])

    def test_init_writes_config_and_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "c.json"
            board_path = Path(tmp) / "b.json"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(
                    ["--config", str(config_path), "--board", str(board_path), "init"]
                )
            self.assertEqual(code, 0)
            self.assertTrue(config_path.is_file())
            self.assertTrue(board_path.is_file())

            # Second init without --force must refuse to overwrite.
            stderr = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                code = main(
                    ["--config", str(config_path), "--board", str(board_path), "init"]
                )
            self.assertEqual(code, 2)
            self.assertIn("already exists", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
