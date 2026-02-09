#!/usr/bin/env python3
"""
MCP Server for Forth CRM (https://client.forthcrm.com)
Exposes Forth CRM API operations as MCP tools for AI assistants.

Transport: JSON-RPC 2.0 over stdio (local) — for HTTP/SSE see server_http.py

Environment variables:
  FORTH_API_KEY   — Your Forth CRM API key (from support@setforth.com)
  FORTH_BASE_URL  — (optional) Override the API base URL
"""

import json
import sys
import traceback
from typing import Any

from forth_crm_client import ForthCRMClient, ForthCRMError

# ── Server metadata ────────────────────────────────────────────
SERVER_NAME = "forthcrm-mcp-server"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-11-25"

# ── Global CRM client ─────────────────────────────────────────
crm = ForthCRMClient()

# ══════════════════════════════════════════════════════════════
#  TOOL DEFINITIONS
# ══════════════════════════════════════════════════════════════

TOOLS = [
    # ── Contacts ─────────────────────────────────────────────
    {
        "name": "search_contacts",
        "description": "Search for contacts in Forth CRM by name, email, phone, or any field. Returns matching contact records.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "term": {"type": "string", "description": "Search term (name, email, phone, etc.)"},
                "type": {"type": "string", "enum": ["All", "Enrolled", "Settlement"], "description": "Filter type (default: All)"},
                "field": {"type": "string", "description": "Optional: search a specific field only"},
            },
            "required": ["term"]
        }
    },
    {
        "name": "get_contact",
        "description": "Get full details of a specific contact by their ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "create_contact",
        "description": "Create a new contact in Forth CRM. Provide any contact fields like firstName, lastName, email, phone, etc.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object", "description": "Contact data (firstName, lastName, email, phone, address, etc.)"}
            },
            "required": ["data"]
        }
    },
    {
        "name": "update_contact",
        "description": "Update an existing contact's information.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID to update"},
                "data": {"type": "object", "description": "Fields to update"}
            },
            "required": ["contact_id", "data"]
        }
    },
    {
        "name": "delete_contact",
        "description": "Delete a contact from Forth CRM.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID to delete"}
            },
            "required": ["contact_id"]
        }
    },

    # ── Debts ────────────────────────────────────────────────
    {
        "name": "get_contact_debts",
        "description": "Get all debts for a contact. Optionally filter by status: all, enrolled, unenrolled, settled, unsettled.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "filter": {"type": "string", "enum": ["all", "enrolled", "unenrolled", "settled", "unsettled"], "description": "Debt filter (default: all)"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "create_debt",
        "description": "Add a new debt to a contact's record.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "data": {"type": "object", "description": "Debt data (creditorName, originalBalance, currentBalance, accountNumber, etc.)"}
            },
            "required": ["contact_id", "data"]
        }
    },
    {
        "name": "update_debt",
        "description": "Update a debt record.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "debt_id": {"type": "integer", "description": "Debt ID"},
                "data": {"type": "object", "description": "Fields to update"}
            },
            "required": ["debt_id", "data"]
        }
    },

    # ── Notes ────────────────────────────────────────────────
    {
        "name": "get_notes",
        "description": "Get all notes for a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "create_note",
        "description": "Add a note to a contact's record.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "data": {"type": "object", "description": "Note data (content, type, etc.)"}
            },
            "required": ["contact_id", "data"]
        }
    },

    # ── Alerts ───────────────────────────────────────────────
    {
        "name": "get_alerts",
        "description": "Get all alerts for a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "create_alert",
        "description": "Create an alert on a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "data": {"type": "object", "description": "Alert data"}
            },
            "required": ["contact_id", "data"]
        }
    },

    # ── Tasks ────────────────────────────────────────────────
    {
        "name": "get_task",
        "description": "Get a task by its ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "Task ID"}
            },
            "required": ["task_id"]
        }
    },
    {
        "name": "create_task",
        "description": "Create a new task in the CRM.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object", "description": "Task data (subject, dueDate, assignedTo, contactId, etc.)"}
            },
            "required": ["data"]
        }
    },
    {
        "name": "complete_task",
        "description": "Mark a task as completed.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "Task ID to complete"}
            },
            "required": ["task_id"]
        }
    },

    # ── Communication ────────────────────────────────────────
    {
        "name": "send_email",
        "description": "Send an email to a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "data": {"type": "object", "description": "Email data (subject, body, templateId, etc.)"}
            },
            "required": ["contact_id", "data"]
        }
    },
    {
        "name": "send_sms",
        "description": "Send an SMS message to a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "data": {"type": "object", "description": "SMS data (message, etc.)"}
            },
            "required": ["contact_id", "data"]
        }
    },

    # ── Settlement Offers ────────────────────────────────────
    {
        "name": "get_settlement_offers",
        "description": "Get settlement offers on a specific debt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "debt_id": {"type": "integer", "description": "Debt ID"}
            },
            "required": ["debt_id"]
        }
    },
    {
        "name": "create_settlement_offer",
        "description": "Create a new settlement offer.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object", "description": "Settlement offer data (debtId, offerAmount, etc.)"}
            },
            "required": ["data"]
        }
    },
    {
        "name": "update_settlement_offer_status",
        "description": "Update the status of a settlement offer.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "offer_id": {"type": "integer", "description": "Settlement offer ID"},
                "data": {"type": "object", "description": "Status data"}
            },
            "required": ["offer_id", "data"]
        }
    },

    # ── Enrollment ───────────────────────────────────────────
    {
        "name": "get_enrollment_details",
        "description": "Get enrollment details for a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "pause_contact",
        "description": "Pause a contact's enrollment/payments.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "resume_payments",
        "description": "Resume payments for a paused contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },

    # ── Transactions ─────────────────────────────────────────
    {
        "name": "get_transactions",
        "description": "Get all transactions for a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },

    # ── Workflow ──────────────────────────────────────────────
    {
        "name": "get_workflow",
        "description": "Get status/workflow history for a contact, or list all available stages and statuses.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID (omit to list all stages/statuses)"}
            }
        }
    },
    {
        "name": "update_contact_status",
        "description": "Update a contact's workflow stage/status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"},
                "data": {"type": "object", "description": "Status data (stageId, statusId)"}
            },
            "required": ["contact_id", "data"]
        }
    },

    # ── Documents ────────────────────────────────────────────
    {
        "name": "get_documents",
        "description": "Get all documents for a contact.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "contact_id": {"type": "integer", "description": "Contact ID"}
            },
            "required": ["contact_id"]
        }
    },
    {
        "name": "generate_document",
        "description": "Generate a document from a template.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "data": {"type": "object", "description": "Document generation data (contactId, templateId, etc.)"}
            },
            "required": ["data"]
        }
    },

    # ── Users & Teams ────────────────────────────────────────
    {
        "name": "get_current_user",
        "description": "Get the currently authenticated user's info.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_users",
        "description": "Get all users in the CRM.",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_teams",
        "description": "Get all teams in the CRM.",
        "inputSchema": {"type": "object", "properties": {}}
    },

    # ── Campaigns ────────────────────────────────────────────
    {
        "name": "get_campaigns",
        "description": "Get all marketing campaigns.",
        "inputSchema": {"type": "object", "properties": {}}
    },

    # ── Utilities ────────────────────────────────────────────
    {
        "name": "search_by_phone",
        "description": "Search for a contact by phone number.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "phone": {"type": "string", "description": "Phone number to search"}
            },
            "required": ["phone"]
        }
    },
    {
        "name": "validate_routing_number",
        "description": "Validate a bank routing number.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "routing_number": {"type": "string", "description": "Routing number to validate"}
            },
            "required": ["routing_number"]
        }
    },
]

# ══════════════════════════════════════════════════════════════
#  RESOURCES
# ══════════════════════════════════════════════════════════════

RESOURCES = [
    {
        "uri": "forthcrm://api-info",
        "name": "Forth CRM API Info",
        "description": "Information about the Forth CRM API connection and available endpoints",
        "mimeType": "application/json"
    },
]

# ══════════════════════════════════════════════════════════════
#  TOOL HANDLERS
# ══════════════════════════════════════════════════════════════

def _ok(result: Any) -> list[dict]:
    """Format a successful tool result."""
    if isinstance(result, dict) or isinstance(result, list):
        return [{"type": "text", "text": json.dumps(result, indent=2, default=str)}]
    return [{"type": "text", "text": str(result)}]


def _err(e: Exception) -> list[dict]:
    """Format an error tool result."""
    if isinstance(e, ForthCRMError):
        msg = f"API Error [{e.status_code}]: {e.message}"
        if e.details:
            msg += f"\nDetails: {json.dumps(e.details, indent=2, default=str) if isinstance(e.details, (dict, list)) else e.details}"
        return [{"type": "text", "text": msg}]
    return [{"type": "text", "text": f"Error: {str(e)}"}]


def handle_tool(name: str, args: dict) -> tuple[list[dict], bool]:
    """Handle a tool call. Returns (content, isError)."""
    try:
        # ── Contacts ─────────────────────────────────
        if name == "search_contacts":
            result = crm.search_contacts(args["term"], args.get("type", "All"), args.get("field"))
        elif name == "get_contact":
            result = crm.get_contact(args["contact_id"])
        elif name == "create_contact":
            result = crm.create_contact(args["data"])
        elif name == "update_contact":
            result = crm.update_contact(args["contact_id"], args["data"])
        elif name == "delete_contact":
            result = crm.delete_contact(args["contact_id"])

        # ── Debts ────────────────────────────────────
        elif name == "get_contact_debts":
            filt = args.get("filter", "all")
            cid = args["contact_id"]
            if filt == "enrolled": result = crm.get_enrolled_debts(cid)
            elif filt == "unenrolled": result = crm.get_unenrolled_debts(cid)
            elif filt == "settled": result = crm.get_settled_debts(cid)
            elif filt == "unsettled": result = crm.get_unsettled_debts(cid)
            else: result = crm.get_contact_debts(cid)
        elif name == "create_debt":
            result = crm.create_debt(args["contact_id"], args["data"])
        elif name == "update_debt":
            result = crm.update_debt(args["debt_id"], args["data"])

        # ── Notes ────────────────────────────────────
        elif name == "get_notes":
            result = crm.get_all_notes(args["contact_id"])
        elif name == "create_note":
            result = crm.create_note(args["contact_id"], args["data"])

        # ── Alerts ───────────────────────────────────
        elif name == "get_alerts":
            result = crm.get_all_alerts(args["contact_id"])
        elif name == "create_alert":
            result = crm.create_alert(args["contact_id"], args["data"])

        # ── Tasks ────────────────────────────────────
        elif name == "get_task":
            result = crm.get_task(args["task_id"])
        elif name == "create_task":
            result = crm.create_task(args["data"])
        elif name == "complete_task":
            result = crm.complete_task(args["task_id"])

        # ── Communication ────────────────────────────
        elif name == "send_email":
            result = crm.send_email(args["contact_id"], args["data"])
        elif name == "send_sms":
            result = crm.send_sms(args["contact_id"], args["data"])

        # ── Settlement ───────────────────────────────
        elif name == "get_settlement_offers":
            result = crm.get_settlement_offers_on_debt(args["debt_id"])
        elif name == "create_settlement_offer":
            result = crm.create_settlement_offer(args["data"])
        elif name == "update_settlement_offer_status":
            result = crm.update_settlement_offer_status(args["offer_id"], args["data"])

        # ── Enrollment ───────────────────────────────
        elif name == "get_enrollment_details":
            result = crm.get_enrollment_details(args["contact_id"])
        elif name == "pause_contact":
            result = crm.pause_contact(args["contact_id"])
        elif name == "resume_payments":
            result = crm.resume_payments(args["contact_id"])

        # ── Transactions ─────────────────────────────
        elif name == "get_transactions":
            result = crm.get_contact_transactions(args["contact_id"])

        # ── Workflow ─────────────────────────────────
        elif name == "get_workflow":
            cid = args.get("contact_id")
            if cid:
                result = crm.get_workflow_history(cid)
            else:
                result = crm.list_stages_statuses()
        elif name == "update_contact_status":
            result = crm.update_contact_status(args["contact_id"], args["data"])

        # ── Documents ────────────────────────────────
        elif name == "get_documents":
            result = crm.get_contact_documents(args["contact_id"])
        elif name == "generate_document":
            result = crm.generate_document(args["data"])

        # ── Users / Teams ────────────────────────────
        elif name == "get_current_user":
            result = crm.get_current_user()
        elif name == "get_users":
            result = crm.get_all_users()
        elif name == "get_teams":
            result = crm.get_all_teams()

        # ── Campaigns ────────────────────────────────
        elif name == "get_campaigns":
            result = crm.get_all_campaigns()

        # ── Utilities ────────────────────────────────
        elif name == "search_by_phone":
            result = crm.search_by_phone(args["phone"])
        elif name == "validate_routing_number":
            result = crm.validate_routing_number(args["routing_number"])

        else:
            return ([{"type": "text", "text": f"Unknown tool: {name}"}], True)

        return (_ok(result), False)

    except ForthCRMError as e:
        return (_err(e), True)
    except Exception as e:
        return (_err(e), True)


# ══════════════════════════════════════════════════════════════
#  RESOURCE HANDLERS
# ══════════════════════════════════════════════════════════════

def handle_resource(uri: str) -> list[dict]:
    if uri == "forthcrm://api-info":
        info = {
            "server": SERVER_NAME,
            "version": SERVER_VERSION,
            "api_base": crm._base,
            "api_key_configured": bool(crm.api_key),
            "total_tools": len(TOOLS),
            "tool_names": [t["name"] for t in TOOLS],
            "documentation": "https://developer.setforth.com/api/forth-crm",
        }
        return [{"uri": uri, "mimeType": "application/json", "text": json.dumps(info, indent=2)}]
    return []


# ══════════════════════════════════════════════════════════════
#  JSON-RPC 2.0 / MCP MESSAGE HANDLING
# ══════════════════════════════════════════════════════════════

def make_response(id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": id, "result": result}

def make_error(id: Any, code: int, message: str, data: Any = None) -> dict:
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": id, "error": err}


def handle_message(msg: dict) -> dict | None:
    method = msg.get("method", "")
    params = msg.get("params", {})
    msg_id = msg.get("id")

    if method == "initialize":
        return make_response(msg_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"subscribe": False, "listChanged": False},
            },
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}
        })

    if method in ("notifications/initialized", "notifications/cancelled"):
        return None

    if method == "ping":
        return make_response(msg_id, {})

    if method == "tools/list":
        return make_response(msg_id, {"tools": TOOLS})

    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments", {})
        content, is_error = handle_tool(tool_name, tool_args)
        return make_response(msg_id, {"content": content, "isError": is_error})

    if method == "resources/list":
        return make_response(msg_id, {"resources": RESOURCES})

    if method == "resources/read":
        uri = params.get("uri", "")
        contents = handle_resource(uri)
        if not contents:
            return make_error(msg_id, -32602, f"Unknown resource: {uri}")
        return make_response(msg_id, {"contents": contents})

    return make_error(msg_id, -32601, f"Method not found: {method}")


# ══════════════════════════════════════════════════════════════
#  STDIO TRANSPORT
# ══════════════════════════════════════════════════════════════

def log(msg: str):
    print(msg, file=sys.stderr, flush=True)


def main():
    log(f"🟢 {SERVER_NAME} v{SERVER_VERSION} starting (MCP {PROTOCOL_VERSION})")
    log(f"   API Base: {crm._base}")
    log(f"   API Key: {'configured ✓' if crm.api_key else '⚠️  NOT SET — set FORTH_API_KEY env var'}")
    log(f"   Tools: {len(TOOLS)}")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            msg = json.loads(line)
        except json.JSONDecodeError as e:
            print(json.dumps(make_error(None, -32700, f"Parse error: {str(e)}")), flush=True)
            continue

        try:
            response = handle_message(msg)
            if response is not None:
                print(json.dumps(response), flush=True)
        except Exception as e:
            log(f"❌ Internal error: {traceback.format_exc()}")
            print(json.dumps(make_error(msg.get("id"), -32603, f"Internal error: {str(e)}")), flush=True)

    log(f"🔴 {SERVER_NAME} shutting down")


if __name__ == "__main__":
    main()
