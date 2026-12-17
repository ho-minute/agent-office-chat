import tempfile
import unittest
from pathlib import Path

from agent_office_chat import Board
from agent_office_chat.errors import BoardError


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "board.json"

    def test_missing_file_is_empty_board(self):
        board = Board.load(self.path)
        self.assertEqual(board.tasks, [])

    def test_add_assigns_sequential_ids_and_persists(self):
        board = Board.load(self.path)
        first = board.add("codex", "@codex one", "one")
        second = board.add("claude", "@claude two", "two")
        board.save()

        self.assertEqual((first.id, second.id), ("t-0001", "t-0002"))
        reloaded = Board.load(self.path)
        self.assertEqual([t.id for t in reloaded.tasks], ["t-0001", "t-0002"])
        self.assertEqual(reloaded.tasks[0].status, "todo")
        self.assertEqual(reloaded.tasks[0].prompt_text, "one")

    def test_status_transitions_persist(self):
        board = Board.load(self.path)
        task = board.add("codex", "@codex one", "one")
        board.set_status(task.id, "doing")
        board.set_status(task.id, "done")
        board.save()
        self.assertEqual(Board.load(self.path).get(task.id).status, "done")

    def test_invalid_status_rejected(self):
        board = Board.load(self.path)
        task = board.add("codex", "@codex one", "one")
        with self.assertRaises(BoardError):
            board.set_status(task.id, "finished")

    def test_unknown_task_id_is_a_clear_error(self):
        board = Board.load(self.path)
        with self.assertRaises(BoardError) as ctx:
            board.get("t-9999")
        self.assertIn("t-9999", str(ctx.exception))

    def test_filter_by_agent_and_status(self):
        board = Board.load(self.path)
        board.add("codex", "@codex one", "one")
        board.add("claude", "@claude two", "two")
        third = board.add("codex", "@codex three", "three")
        board.set_status(third.id, "done")

        self.assertEqual(len(board.filter(agent="codex")), 2)
        self.assertEqual(len(board.filter(status="done")), 1)
        self.assertEqual(len(board.filter(agent="codex", status="todo")), 1)
        with self.assertRaises(BoardError):
            board.filter(status="finished")

    def test_corrupt_board_file_is_a_clear_error(self):
        self.path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(BoardError):
            Board.load(self.path)


if __name__ == "__main__":
    unittest.main()
