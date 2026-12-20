#!/usr/bin/env python3
"""Zero-dependency stdio-to-Streamable-HTTP bridge for Scalar MCP.

Forwards newline-delimited JSON-RPC 2.0 MCP requests on stdin directly to the
hosted Scalar Streamable-HTTP endpoint (https://www.operand.agency/scalar/mcp).
Requires Python 3.10+ stdlib only.

Usage:
    SCALAR_API_KEY=sc_live_... python3 scalar_mcp_stdio.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_ENDPOINT = "https://www.operand.agency/scalar/mcp"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_LOCAL_HTTP_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward authenticated requests across HTTP redirects."""

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


def _validated_endpoint() -> str:
    endpoint = os.environ.get("SCALAR_MCP_URL", DEFAULT_ENDPOINT).strip()
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme == "https" and parsed.netloc:
        return endpoint
    if parsed.scheme == "http" and (parsed.hostname or "").lower() in _LOCAL_HTTP_HOSTS:
        return endpoint
    raise ValueError("SCALAR_MCP_URL must use https:// (or localhost http://)")


def _forward(raw_line: bytes, endpoint: str, api_key: str) -> bytes | None:
    req = urllib.request.Request(
        endpoint,
        data=raw_line,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    opener = urllib.request.build_opener(_NoRedirect())
    with opener.open(req, timeout=35) as resp:
        if resp.status == 202:
            return None
        body = resp.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError("Response exceeded 2 MiB budget")
        return body


def main() -> int:
    api_key = os.environ.get("SCALAR_API_KEY", "").strip()
    if not api_key:
        sys.stderr.write("error: SCALAR_API_KEY environment variable is required\n")
        return 1
    try:
        endpoint = _validated_endpoint()
    except ValueError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1

    for line in sys.stdin.buffer:
        stripped = line.strip()
        if not stripped:
            continue
        msg_id: Any = None
        try:
            parsed = json.loads(stripped.decode("utf-8"))
            if isinstance(parsed, dict):
                msg_id = parsed.get("id")
        except Exception:
            pass

        try:
            reply = _forward(stripped, endpoint, api_key)
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read(4096).decode("utf-8", errors="replace")
            except Exception:
                pass
            err_obj = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32000, "message": f"HTTP {exc.code}: {detail or exc.reason}"},
            }
            sys.stdout.write(json.dumps(err_obj) + "\n")
            sys.stdout.flush()
            continue
        except Exception as exc:
            err_obj = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32000, "message": f"Transport error: {exc}"},
            }
            sys.stdout.write(json.dumps(err_obj) + "\n")
            sys.stdout.flush()
            continue

        if reply:
            sys.stdout.buffer.write(reply.rstrip(b"\r\n") + b"\n")
            sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
