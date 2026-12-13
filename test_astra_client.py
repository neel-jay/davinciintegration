"""Tests for the GPT Astra 6.3 client (mock transport, no network/keys).

Run with:  python -m unittest test_astra_client test_natural_language_parser -v
"""
import json
import unittest

from astra_client import (
    DEFAULT_MODEL, AstraClient, AstraConfig, AstraError, AstraNotConfigured,
)


def fake_transport(status=200, content='{"command_type":"export","parameters":{"format":"mp4"}}'):
    def transport(method, url, headers, body, timeout):
        assert method == "POST"
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer test-key"
        payload = json.loads(body)
        assert payload["model"] == DEFAULT_MODEL
        reply = {"choices": [{"message": {"content": content}}]}
        return status, json.dumps(reply).encode()
    return transport


def make_client(**kw):
    cfg = AstraConfig(api_key="test-key", **kw)
    return AstraClient(config=cfg, transport=fake_transport())


class TestAstraClient(unittest.TestCase):
    def test_parse_command_success(self):
        got = make_client().parse_command("export this as mp4")
        self.assertEqual(got["command_type"], "export")
        self.assertEqual(got["parameters"]["format"], "mp4")

    def test_parse_command_tolerates_code_fence(self):
        client = AstraClient(
            config=AstraConfig(api_key="test-key"),
            transport=fake_transport(content='```json\n{"command_type":"switch_page","parameters":{"page":"color"}}\n```'),
        )
        self.assertEqual(client.parse_command("go to color")["command_type"], "switch_page")

    def test_not_configured_without_key(self):
        client = AstraClient(config=AstraConfig(api_key=None))
        self.assertFalse(client.config.enabled)
        with self.assertRaises(AstraNotConfigured):
            client.parse_command("anything")

    def test_http_error_raises(self):
        client = AstraClient(config=AstraConfig(api_key="test-key"),
                              transport=fake_transport(status=401, content="bad key"))
        with self.assertRaises(AstraError):
            client.parse_command("export")

    def test_unknown_command_type_rejected(self):
        client = AstraClient(
            config=AstraConfig(api_key="test-key"),
            transport=fake_transport(content='{"command_type":"explode","parameters":{}}'),
        )
        with self.assertRaises(AstraError):
            client.parse_command("explode it")


if __name__ == "__main__":
    unittest.main()
