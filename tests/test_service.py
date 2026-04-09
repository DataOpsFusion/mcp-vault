from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.vault_service import VaultService
from settings import Settings


class _FakeClient:
    def is_authenticated(self) -> bool:
        return True


class VaultServiceTest(unittest.TestCase):
    def test_health_uses_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            service = VaultService(
                Settings(
                    addr="http://127.0.0.1:8200",
                    namespace="ns",
                    token="token",
                    token_file="/missing",
                    kv_mount="secret",
                    port=8893,
                    timeout_seconds=5,
                    verify=False,
                    ca_cert=None,
                )
            )
            service._client = lambda: _FakeClient()  # type: ignore[method-assign]

            health = service.health()

            self.assertTrue(health["authenticated"])
            self.assertEqual(health["address"], "http://127.0.0.1:8200")


if __name__ == "__main__":
    unittest.main()
