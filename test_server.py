#!/usr/bin/env python3
"""Tests for the Forth CRM MCP Server — validates protocol layer."""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("FORTH_API_KEY", "test-key-for-testing")

from server import handle_message


def test_mcp_protocol():
    print("═══ FORTH CRM MCP SERVER — PROTOCOL TESTS ═══\n")
    passed = 0
    failed = 0

    def check(desc, message, check_fn):
        nonlocal passed, failed
        response = handle_message(message)
        ok = check_fn(response)
        status = "✅" if ok else "❌"
        if ok:
            passed += 1
        else:
            failed += 1
        print(f"  {status} {desc}")
        if not ok:
            print(f"     Response: {json.dumps(response, indent=2)[:500]}")

    # Initialize
    check("Initialize handshake",
          {"jsonrpc": "2.0", "id": 1, "method": "initialize",
           "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                      "clientInfo": {"name": "test", "version": "1.0"}}},
          lambda r: r and r["result"]["protocolVersion"] == "2025-11-25"
                    and r["result"]["serverInfo"]["name"] == "forthcrm-mcp-server")

    # Notification
    check("Initialized notification returns None",
          {"jsonrpc": "2.0", "method": "notifications/initialized"},
          lambda r: r is None)

    # Ping
    check("Ping responds",
          {"jsonrpc": "2.0", "id": 2, "method": "ping"},
          lambda r: r and "result" in r)

    # List tools
    check("Lists all 34 tools",
          {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}},
          lambda r: r and len(r["result"]["tools"]) == 34)

    # Verify key tool names exist
    check("Has search_contacts tool",
          {"jsonrpc": "2.0", "id": 4, "method": "tools/list", "params": {}},
          lambda r: r and any(t["name"] == "search_contacts" for t in r["result"]["tools"]))

    check("Has get_contact_debts tool",
          {"jsonrpc": "2.0", "id": 5, "method": "tools/list", "params": {}},
          lambda r: r and any(t["name"] == "get_contact_debts" for t in r["result"]["tools"]))

    check("Has create_settlement_offer tool",
          {"jsonrpc": "2.0", "id": 6, "method": "tools/list", "params": {}},
          lambda r: r and any(t["name"] == "create_settlement_offer" for t in r["result"]["tools"]))

    check("Has send_email tool",
          {"jsonrpc": "2.0", "id": 7, "method": "tools/list", "params": {}},
          lambda r: r and any(t["name"] == "send_email" for t in r["result"]["tools"]))

    check("Has get_enrollment_details tool",
          {"jsonrpc": "2.0", "id": 8, "method": "tools/list", "params": {}},
          lambda r: r and any(t["name"] == "get_enrollment_details" for t in r["result"]["tools"]))

    # Tool schemas are valid
    check("All tools have inputSchema",
          {"jsonrpc": "2.0", "id": 9, "method": "tools/list", "params": {}},
          lambda r: r and all("inputSchema" in t for t in r["result"]["tools"]))

    check("All tools have description",
          {"jsonrpc": "2.0", "id": 10, "method": "tools/list", "params": {}},
          lambda r: r and all(len(t.get("description", "")) > 10 for t in r["result"]["tools"]))

    # List resources
    check("Lists resources",
          {"jsonrpc": "2.0", "id": 11, "method": "resources/list", "params": {}},
          lambda r: r and len(r["result"]["resources"]) >= 1)

    # Read resource
    check("Read api-info resource",
          {"jsonrpc": "2.0", "id": 12, "method": "resources/read",
           "params": {"uri": "forthcrm://api-info"}},
          lambda r: r and "forthcrm-mcp-server" in r["result"]["contents"][0]["text"])

    # Unknown tool
    check("Unknown tool returns error content",
          {"jsonrpc": "2.0", "id": 13, "method": "tools/call",
           "params": {"name": "nonexistent_tool", "arguments": {}}},
          lambda r: r and r["result"]["isError"] == True)

    # Unknown method
    check("Unknown method returns JSON-RPC error",
          {"jsonrpc": "2.0", "id": 99, "method": "fake/method", "params": {}},
          lambda r: r and "error" in r)

    # Tool call (will fail with connection error since no real API, but should handle gracefully)
    check("Tool call handles connection error gracefully",
          {"jsonrpc": "2.0", "id": 14, "method": "tools/call",
           "params": {"name": "get_current_user", "arguments": {}}},
          lambda r: r and r["result"]["isError"] == True and len(r["result"]["content"]) > 0)

    check("search_contacts handles connection error gracefully",
          {"jsonrpc": "2.0", "id": 15, "method": "tools/call",
           "params": {"name": "search_contacts", "arguments": {"term": "John"}}},
          lambda r: r and r["result"]["isError"] == True)

    print(f"\n  Results: {passed} passed, {failed} failed\n")
    return failed == 0


if __name__ == "__main__":
    ok = test_mcp_protocol()
    if ok:
        print("🎉 All protocol tests passed!")
        sys.exit(0)
    else:
        print("💥 Some tests failed.")
        sys.exit(1)
