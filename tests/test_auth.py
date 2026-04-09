import pathlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from auth import TokenSources, resolve_token


class TestResolveToken(unittest.TestCase):
    def test_env_token_wins(self):
        sources = TokenSources(token="abc", token_file="/does/not/matter")
        token = resolve_token(
            sources,
            exists=lambda _: True,
            read_text=lambda _: "filetoken",
        )
        self.assertEqual(token, "abc")

    def test_token_file_used_when_no_env_token(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "token"
            p.write_text("fromfile\n", encoding="utf-8")
            sources = TokenSources(token="", token_file=str(p))
            token = resolve_token(sources)
            self.assertEqual(token, "fromfile")

    def test_missing_token_raises(self):
        sources = TokenSources(token="", token_file="/missing")
        with self.assertRaises(RuntimeError):
            resolve_token(sources, exists=lambda _: False, read_text=lambda _: "")
