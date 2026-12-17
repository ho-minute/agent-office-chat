import json
import tempfile
import unittest
from pathlib import Path

from agent_office_chat import load_config, parse_config
from agent_office_chat.config import example_config
from agent_office_chat.errors import ConfigError


class ConfigTests(unittest.TestCase):
    def test_example_config_is_valid(self):
        config = parse_config(example_config())
        self.assertEqual(
            config.agent_names, ["codex", "claude", "antigravity", "muse"]
        )
        self.assertEqual(config.resolve("agy"), "antigravity")
        self.assertEqual(config.resolve("CODEX"), "codex")
        self.assertIsNone(config.resolve("nobody"))

    def test_missing_file_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConfigError) as ctx:
                load_config(Path(tmp) / "nope.json")
            self.assertIn("not found", str(ctx.exception))
            self.assertIn("init", str(ctx.exception))

    def test_invalid_json_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ConfigError) as ctx:
                load_config(path)
            self.assertIn("not valid JSON", str(ctx.exception))

    def test_load_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps(example_config()), encoding="utf-8")
            config = load_config(path)
            self.assertIn("codex", config.agents)

    def test_empty_agents_rejected(self):
        with self.assertRaises(ConfigError):
            parse_config({"agents": {}})

    def test_missing_command_rejected(self):
        with self.assertRaises(ConfigError):
            parse_config({"agents": {"codex": {"role": "Implementation"}}})

    def test_command_must_be_list_of_strings(self):
        with self.assertRaises(ConfigError):
            parse_config({"agents": {"codex": {"command": "codex exec"}}})
        with self.assertRaises(ConfigError):
            parse_config({"agents": {"codex": {"command": []}}})

    def test_reserved_agent_name_rejected(self):
        with self.assertRaises(ConfigError):
            parse_config({"agents": {"all": {"command": ["x", "{prompt}"]}}})

    def test_unknown_keys_rejected(self):
        with self.assertRaises(ConfigError):
            parse_config(
                {"agents": {"codex": {"command": ["x"], "comand": ["y"]}}}
            )
        with self.assertRaises(ConfigError):
            parse_config(
                {"agents": {"codex": {"command": ["x"]}}, "extra": True}
            )

    def test_alias_shadowing_agent_rejected(self):
        with self.assertRaises(ConfigError):
            parse_config(
                {
                    "agents": {
                        "codex": {"command": ["x"], "aliases": ["claude"]},
                        "claude": {"command": ["y"]},
                    }
                }
            )


if __name__ == "__main__":
    unittest.main()
