import io
import json
import unittest

from agent_test_platform.mcp_server import MCPServer


class FakeAdapter:
    def list_tools(self):
        return [
            {
                "name": "demo_tool",
                "title": "Demo Tool",
                "description": "Demo",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
                "outputSchema": {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]},
            }
        ]

    def call_tool(self, name, arguments):
        if name != "demo_tool":
            raise ValueError(f"Unexpected tool: {name}")
        return {
            "content": [{"type": "text", "text": json.dumps({"ok": True})}],
            "structuredContent": {"ok": True},
            "isError": False,
        }


class MCPServerTests(unittest.TestCase):
    def test_initialize_and_list_tools(self):
        server = MCPServer(adapter=FakeAdapter())
        init_response = server.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-11-25"},
            }
        )
        self.assertEqual(init_response["result"]["protocolVersion"], "2025-11-25")

        self.assertIsNone(server.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))

        list_response = server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(list_response["result"]["tools"][0]["name"], "demo_tool")

    def test_tools_call_returns_structured_result(self):
        server = MCPServer(adapter=FakeAdapter())
        server.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}})
        server.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"})

        call_response = server.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "demo_tool", "arguments": {}},
            }
        )
        self.assertFalse(call_response["result"]["isError"])
        self.assertTrue(call_response["result"]["structuredContent"]["ok"])

    def test_calls_before_initialization_are_rejected(self):
        server = MCPServer(adapter=FakeAdapter())
        response = server.handle_message({"jsonrpc": "2.0", "id": 5, "method": "tools/list"})
        self.assertEqual(response["error"]["code"], -32002)

    def test_initialize_falls_back_to_supported_legacy_version(self):
        server = MCPServer(adapter=FakeAdapter())
        init_response = server.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-06-18"},
            }
        )
        self.assertEqual(init_response["result"]["protocolVersion"], "2025-06-18")

    def test_serve_forever_supports_line_delimited_json(self):
        server = MCPServer(adapter=FakeAdapter())
        stdin = io.BytesIO(
            b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}\n'
        )
        stdout = io.BytesIO()
        stderr = io.StringIO()

        server.serve_forever(stdin=stdin, stdout=stdout, stderr=stderr)

        response = json.loads(stdout.getvalue().decode("utf-8").strip())
        self.assertEqual(response["result"]["protocolVersion"], "2025-11-25")

    def test_serve_forever_supports_content_length_frames(self):
        server = MCPServer(adapter=FakeAdapter())
        request = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-11-25"},
            },
            separators=(",", ":"),
        ).encode("utf-8")
        stdin = io.BytesIO(f"Content-Length: {len(request)}\r\n\r\n".encode("ascii") + request)
        stdout = io.BytesIO()
        stderr = io.StringIO()

        server.serve_forever(stdin=stdin, stdout=stdout, stderr=stderr)

        raw = stdout.getvalue().decode("utf-8")
        header, payload = raw.split("\r\n\r\n", 1)
        self.assertIn("Content-Length:", header)
        response = json.loads(payload)
        self.assertEqual(response["result"]["protocolVersion"], "2025-11-25")
