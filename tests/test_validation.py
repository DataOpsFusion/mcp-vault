import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from validation import normalize_list_prefix, normalize_mount, normalize_secret_path


class TestValidation(unittest.TestCase):
    def test_normalize_mount_ok(self):
        self.assertEqual(normalize_mount("secret"), "secret")
        self.assertEqual(normalize_mount(" secret "), "secret")

    def test_normalize_mount_rejects_slash(self):
        with self.assertRaises(ValueError):
            normalize_mount("secret/child")

    def test_normalize_mount_rejects_empty(self):
        with self.assertRaises(ValueError):
            normalize_mount("   ")

    def test_normalize_secret_path_ok(self):
        self.assertEqual(normalize_secret_path("email/lowlevel"), "email/lowlevel")
        self.assertEqual(normalize_secret_path("/email/lowlevel/"), "email/lowlevel")

    def test_normalize_secret_path_rejects_traversal(self):
        for bad in ("../x", "x/..", "./x", "x/./y"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    normalize_secret_path(bad)

    def test_normalize_list_prefix_allows_root(self):
        self.assertEqual(normalize_list_prefix(""), "")
        self.assertEqual(normalize_list_prefix("   "), "")
        self.assertEqual(normalize_list_prefix("/"), "")

    def test_normalize_list_prefix_validates(self):
        self.assertEqual(normalize_list_prefix("email/"), "email")
        with self.assertRaises(ValueError):
            normalize_list_prefix("email/../x")
