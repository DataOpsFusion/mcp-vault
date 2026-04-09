import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from client import ClientConfig, build_hvac_client


class _FakeClient:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def is_authenticated(self):
        return True


class _FakeRejectClient(_FakeClient):
    def is_authenticated(self):
        return False


class TestClientBuilder(unittest.TestCase):
    def test_build_client_passes_expected_kwargs(self):
        cfg = ClientConfig(
            addr="http://127.0.0.1:8200",
            namespace="ns",
            timeout_seconds=5,
            verify=False,
            ca_cert=None,
        )
        client = build_hvac_client(cfg, token="t", hvac_client_factory=_FakeClient)
        self.assertEqual(client.kwargs["url"], "http://127.0.0.1:8200")
        self.assertEqual(client.kwargs["token"], "t")
        self.assertEqual(client.kwargs["namespace"], "ns")
        self.assertEqual(client.kwargs["timeout"], 5)
        self.assertEqual(client.kwargs["verify"], False)

    def test_ca_cert_overrides_verify_flag(self):
        cfg = ClientConfig(
            addr="https://vault.local:8200",
            namespace=None,
            timeout_seconds=5,
            verify=True,
            ca_cert="/ca.pem",
        )
        client = build_hvac_client(cfg, token="t", hvac_client_factory=_FakeClient)
        self.assertEqual(client.kwargs["verify"], "/ca.pem")

    def test_auth_failure_raises(self):
        cfg = ClientConfig(
            addr="http://127.0.0.1:8200",
            namespace=None,
            timeout_seconds=5,
            verify=False,
            ca_cert=None,
        )
        with self.assertRaises(RuntimeError):
            build_hvac_client(cfg, token="t", hvac_client_factory=_FakeRejectClient, check_auth=True)
