"""
GPT Astra 6.3 client for the DaVinci Resolve integration.

Talks to any OpenAI-compatible chat-completions endpoint configured for
GPT Astra 6.3 (see ``ASTRA_BASE_URL`` / ``ASTRA_MODEL`` env vars). Stdlib
only — no third-party dependencies — and the HTTP transport is injectable
so the client is fully unit-testable without network access or API keys.

Configuration (environment variables):
    ASTRA_API_KEY   API key for the Astra endpoint (required to enable)
    ASTRA_BASE_URL  Base URL of the OpenAI-compatible API
                    (default: https://api.openai.com/v1)
    ASTRA_MODEL     Model id (default: gpt-astra-6.3)
"""

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

logger_name = "astra_client"

DEFAULT_MODEL = "gpt-astra-6.3"
MODEL_LABEL = "GPT Astra 6.3"
DEFAULT_BASE_URL = "https://api.openai.com/v1"

# Command types the parser knows about; Astra must answer with one of these.
ALLOWED_COMMANDS = {
    "create_project", "load_project", "create_timeline", "import_media",
    "add_clip", "cut_clip", "trim_clip", "split_clip", "move_clip",
    "delete_clip", "apply_color", "add_transition", "export",
    "switch_page", "unknown",
}

_PARSE_SYSTEM_PROMPT = (
    "You convert natural-language DaVinci Resolve editing instructions into "
    "structured commands. Reply with ONLY a JSON object of the form "
    '{"command_type": "<type>", "parameters": {...}}. command_type must be '
    f"one of: {', '.join(sorted(ALLOWED_COMMANDS))}. Put extracted values "
    "(project/timeline names, file paths, times, resolutions, page names) "
    "in parameters. Use \"unknown\" if the instruction cannot be mapped."
)


class AstraError(RuntimeError):
    """Any failure talking to GPT Astra 6.3."""


class AstraNotConfigured(AstraError):
    """Raised when no API key is configured for Astra."""


def _urllib_transport(method: str, url: str, headers: Dict[str, str],
                      body: bytes, timeout: float) -> Tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec - configured endpoint
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except urllib.error.URLError as e:
        raise AstraError(f"Cannot reach GPT Astra 6.3 endpoint {url}: {e}") from e


@dataclass
class AstraConfig:
    api_key: Optional[str] = None
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    timeout: float = 30.0

    @classmethod
    def from_env(cls) -> "AstraConfig":
        return cls(
            api_key=os.environ.get("ASTRA_API_KEY") or os.environ.get("GPT_ASTRA_API_KEY"),
            base_url=os.environ.get("ASTRA_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
            model=os.environ.get("ASTRA_MODEL", DEFAULT_MODEL),
            timeout=float(os.environ.get("ASTRA_TIMEOUT", "30")),
        )

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)


# transport signature: (method, url, headers, body, timeout) -> (status, bytes)
Transport = Callable[[str, str, Dict[str, str], bytes, float], Tuple[int, bytes]]


@dataclass
class AstraClient:
    """Minimal GPT Astra 6.3 chat-completions client."""

    config: AstraConfig = field(default_factory=AstraConfig.from_env)
    transport: Transport = _urllib_transport

    @property
    def model(self) -> str:
        return self.config.model

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        """Send a chat completion and return the assistant's text."""
        if not self.config.enabled:
            raise AstraNotConfigured(
                "GPT Astra 6.3 is not configured: set ASTRA_API_KEY "
                "(and optionally ASTRA_BASE_URL / ASTRA_MODEL)."
            )
        payload = json.dumps({
            "model": self.config.model,
            "messages": messages,
            "temperature": temperature,
        }).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        status, raw = self.transport(
            "POST", f"{self.config.base_url}/chat/completions",
            headers, payload, self.config.timeout,
        )
        if status != 200:
            raise AstraError(
                f"GPT Astra 6.3 request failed (HTTP {status}): "
                f"{raw.decode('utf-8', 'replace')[:300]}"
            )
        try:
            data = json.loads(raw)
            return data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise AstraError(f"Unexpected GPT Astra 6.3 response shape: {e}") from e

    def parse_command(self, text: str) -> Dict[str, Any]:
        """Ask GPT Astra 6.3 to map ``text`` to a structured command.

        Returns ``{"command_type": ..., "parameters": {...}}``. Raises
        :class:`AstraError` on transport/parse failures so callers can
        fall back gracefully.
        """
        reply = self.chat([
            {"role": "system", "content": _PARSE_SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ])
        parsed = _extract_json(reply)
        if not isinstance(parsed, dict):
            raise AstraError(f"GPT Astra 6.3 did not return a JSON object: {reply[:200]!r}")
        command_type = str(parsed.get("command_type", "unknown")).lower()
        if command_type not in ALLOWED_COMMANDS:
            raise AstraError(f"GPT Astra 6.3 returned unknown command_type {command_type!r}")
        params = parsed.get("parameters") or {}
        if not isinstance(params, dict):
            raise AstraError("GPT Astra 6.3 returned non-object parameters")
        return {"command_type": command_type, "parameters": params}


def _extract_json(text: str) -> Any:
    """Parse JSON from a model reply, tolerating markdown code fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].lstrip()
    try:
        return json.loads(cleaned)
    except ValueError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise AstraError(f"GPT Astra 6.3 reply contains no JSON: {text[:200]!r}")
        return json.loads(cleaned[start:end + 1])
