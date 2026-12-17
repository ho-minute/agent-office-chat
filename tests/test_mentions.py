import unittest

from agent_office_chat import parse_config, parse_mentions, strip_mentions
from agent_office_chat.errors import MentionError


def make_config():
    return parse_config(
        {
            "agents": {
                "codex": {"command": ["codex", "exec", "{prompt}"]},
                "claude": {"command": ["claude", "-p", "{prompt}"]},
                "antigravity": {
                    "command": ["agy", "{prompt}"],
                    "aliases": ["agy"],
                },
            }
        }
    )


class MentionParsingTests(unittest.TestCase):
    def setUp(self):
        self.config = make_config()

    def test_single_mention(self):
        self.assertEqual(
            parse_mentions("@codex fix the parser", self.config), ["codex"]
        )

    def test_multiple_mentions_keep_order(self):
        self.assertEqual(
            parse_mentions("@claude @codex look at this", self.config),
            ["claude", "codex"],
        )

    def test_duplicate_mentions_are_removed(self):
        self.assertEqual(
            parse_mentions("@codex @codex @Codex again", self.config), ["codex"]
        )

    def test_all_expands_to_every_agent(self):
        self.assertEqual(
            parse_mentions("@all review the release", self.config),
            ["codex", "claude", "antigravity"],
        )

    def test_korean_all_expands_to_every_agent(self):
        self.assertEqual(
            parse_mentions("@전체 릴리스 검토해줘", self.config),
            ["codex", "claude", "antigravity"],
        )

    def test_all_plus_specific_agent_dedupes(self):
        self.assertEqual(
            parse_mentions("@all @codex review", self.config),
            ["codex", "claude", "antigravity"],
        )

    def test_alias_resolves_to_canonical_name(self):
        self.assertEqual(
            parse_mentions("@agy try another approach", self.config),
            ["antigravity"],
        )

    def test_unknown_agent_is_a_clear_error(self):
        with self.assertRaises(MentionError) as ctx:
            parse_mentions("@nobody do this", self.config)
        self.assertIn("Unknown agent @nobody", str(ctx.exception))
        self.assertIn("@codex", str(ctx.exception))

    def test_missing_mention_is_a_clear_error(self):
        with self.assertRaises(MentionError):
            parse_mentions("fix the parser", self.config)

    def test_email_like_text_is_not_a_mention(self):
        with self.assertRaises(MentionError):
            parse_mentions("mail me at user@codex please", self.config)

    def test_strip_mentions(self):
        self.assertEqual(
            strip_mentions("@codex @claude fix   the parser"), "fix the parser"
        )
        self.assertEqual(strip_mentions("@전체 검토해줘"), "검토해줘")


if __name__ == "__main__":
    unittest.main()
