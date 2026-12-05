#!/usr/bin/env python3
"""Offline tests for the PR-based account mandate synchronizer."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("mandate_sync", ROOT / "tools" / "account_mandate_sync.py")
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


class MandateSyncTests(unittest.TestCase):
    def test_extract_marked_block(self):
        source = "intro\n" + SYNC.BEGIN + "\nrule\n" + SYNC.END + "\nfooter"
        self.assertIn("rule", SYNC.extract_block(source))

    def test_replace_only_managed_block(self):
        old = "# local\n\n" + SYNC.BEGIN + "\nold\n" + SYNC.END + "\n\nlocal rule\n"
        new = SYNC.BEGIN + "\nnew\n" + SYNC.END
        result, changed = SYNC.merge_block(old, new)
        self.assertTrue(changed)
        self.assertIn("# local", result)
        self.assertIn("local rule", result)
        self.assertIn("new", result)
        self.assertNotIn("old", result)

    def test_insert_preserves_existing_instructions(self):
        old = "# Local agent rules\n\nDo not overwrite this.\n"
        result, changed = SYNC.merge_block(old, SYNC.BEGIN + "\nmandate\n" + SYNC.END)
        self.assertTrue(changed)
        self.assertIn("Do not overwrite this.", result)
        self.assertIn("mandate", result)

    def test_idempotent(self):
        block = SYNC.BEGIN + "\nmandate\n" + SYNC.END
        once, _ = SYNC.merge_block("# Local\n\n", block)
        twice, changed = SYNC.merge_block(once, block)
        self.assertFalse(changed)
        self.assertEqual(once, twice)


if __name__ == "__main__":
    unittest.main(verbosity=2)
