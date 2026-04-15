from __future__ import annotations

import json
import sys
from typing import Any, BinaryIO, TextIO

from .tool_adapter import InvalidArgumentsError, ToolAdapter, ToolAdapterError, UnknownToolError


SUPPORTED_PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18")
PROTOCOL_VERSION = SUPPORTED_PROTOCOL_VERSIONS[0]


class MCPServer:
    def __init__(self, adapter: ToolAdapter | None = None) -> None:
        self.adapter = adapter or ToolAdapter()
        self._initialized = False

    def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params") or {}

        if method == "notifications/initialized":
            self._initialized = True
            return None

        if method == "initialize":
            requested_version = params.get("protocolVersion", PROTOCOL_VERSION)
            negotiated_version = (
                requested_version
                if requested_version in SUPPORTED_PROTOCOL_VERSIONS
                else PROTOCOL_VERSION
            )
            return self._result(
                request_id,
                {
                    "protocolVersion": negotiated_version,
                    "capabilities": {
                        "tools": {
                            "listChanged": False,
                        }
                    },
                    "serverInfo": {
                        "name": "agent-test-platform",
                        "title": "Agent Test Platform MCP Server",
                        "version": "1.0.0",
                    },
                    "instructions": (
                        "Use list_example_cases to discover runnable samples. "
                        "Use run_test_case for saved or inline cases, "
                        "draft_case_from_ticket for natural-language bug tickets, "
                        "promote_trace_to_case to convert successful traces into DSL drafts, "
                        "and replay_test_result to rerun a saved result."
                    ),
                },
            )

        if method == "ping":
            return self._result(request_id, {})

        if not self._initialized:
            return self._error(
                request_id,
                code=-32002,
                message="Server not initialized. Send initialize, then notifications/initialized first.",
            )

        if method == "tools/list":
            return self._result(request_id, {"tools": self.adapter.list_tools()})

        if method == "tools/call":
            try:
                name = params.get("name", "")
                arguments = params.get("arguments") or {}
                if not name:
                    raise InvalidArgumentsError("Missing tool name.")
                result = self.adapter.call_tool(name, arguments)
                return self._result(request_id, result)
            except UnknownToolError as exc:
                return self._error(request_id, code=-32602, message=str(exc))
            except InvalidArgumentsError as exc:
                return self._error(request_id, code=-32602, message=str(exc))
            except ToolAdapterError as exc:
                return self._tool_error(request_id, str(exc))
            except Exception as exc:
                return self._tool_error(request_id, f"{type(exc).__name__}: {exc}")

        return self._error(request_id, code=-32601, message=f"Method not found: {method}")

    def serve_forever(
        self,
        stdin: BinaryIO | None = None,
        stdout: BinaryIO | None = None,
        stderr: TextIO | None = None,
    ) -> int:
        source = stdin or sys.stdin.buffer
        sink = stdout or sys.stdout.buffer
        log = stderr or sys.stderr

        while True:
            incoming = self._read_message(source)
            if incoming is None:
                break

            payload, transport = incoming
            try:
                message = json.loads(payload)
            except json.JSONDecodeError as exc:
                response = self._error(None, code=-32700, message=f"Parse error: {exc.msg}")
                self._write_message(sink, response, transport)
                continue

            response = self.handle_message(message)
            if response is not None:
                self._write_message(sink, response, transport)

        log.write("MCP server stdin closed, shutting down.\n")
        log.flush()
        return 0

    def _read_message(self, source: BinaryIO) -> tuple[str, str] | None:
        while True:
            first_line = source.readline()
            if not first_line:
                return None

            if not first_line.strip():
                continue

            stripped = first_line.lstrip()
            if stripped.startswith((b"{", b"[")):
                return first_line.decode("utf-8"), "line"

            headers = self._read_headers(source, first_line)
            content_length = int(headers.get("content-length", "0"))
            if content_length <= 0:
                return first_line.decode("utf-8"), "line"

            payload = source.read(content_length)
            if not payload:
                return None
            return payload.decode("utf-8"), "content-length"

    def _read_headers(self, source: BinaryIO, first_line: bytes) -> dict[str, str]:
        headers: dict[str, str] = {}
        line = first_line
        while line:
            stripped = line.strip()
            if not stripped:
                break
            name, _, value = stripped.partition(b":")
            if not _:
                break
            headers[name.decode("ascii", "ignore").lower()] = value.decode("utf-8", "ignore").strip()
            line = source.readline()
        return headers

    def _result(self, request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": result,
        }

    def _error(self, request_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": code,
                "message": message,
            },
        }

    def _tool_error(self, request_id: Any, message: str) -> dict[str, Any]:
        return self._result(
            request_id,
            {
                "content": [
                    {
                        "type": "text",
                        "text": message,
                    }
                ],
                "isError": True,
            },
        )

    def _write_message(self, sink: BinaryIO, payload: dict[str, Any], transport: str) -> None:
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if transport == "content-length":
            sink.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii"))
            sink.write(encoded)
        else:
            sink.write(encoded + b"\n")
        sink.flush()


def main() -> int:
    return MCPServer().serve_forever()


if __name__ == "__main__":
    raise SystemExit(main())
