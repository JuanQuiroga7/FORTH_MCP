#!/usr/bin/env python3
"""
HTTP/SSE transport for the Forth CRM MCP Server.
Deploy on Railway, Render, Fly.io, etc.

Endpoints:
  GET  /           → Health check
  GET  /sse        → SSE stream (server-to-client)
  POST /messages   → Client-to-server JSON-RPC messages
"""

import asyncio
import json
import os
import sys
import uuid

from aiohttp import web

sys.path.insert(0, os.path.dirname(__file__))
from server import handle_message, SERVER_NAME, SERVER_VERSION, PROTOCOL_VERSION, crm


class SSESession:
    def __init__(self, session_id: str, response: web.StreamResponse):
        self.session_id = session_id
        self.response = response
        self.queue: asyncio.Queue = asyncio.Queue()

    async def send_event(self, data: str, event: str = "message"):
        payload = f"event: {event}\ndata: {data}\n\n"
        await self.response.write(payload.encode("utf-8"))


sessions: dict[str, SSESession] = {}


async def handle_health(request: web.Request) -> web.Response:
    return web.json_response({
        "status": "ok",
        "server": SERVER_NAME,
        "version": SERVER_VERSION,
        "protocol": PROTOCOL_VERSION,
        "api_key_configured": bool(crm.api_key),
    })


async def handle_sse(request: web.Request) -> web.StreamResponse:
    session_id = str(uuid.uuid4())
    response = web.StreamResponse(
        status=200, reason="OK",
        headers={
            "Content-Type": "text/event-stream",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        },
    )
    await response.prepare(request)

    session = SSESession(session_id, response)
    sessions[session_id] = session

    messages_url = f"/messages?sessionId={session_id}"
    await session.send_event(messages_url, event="endpoint")

    print(f"[SSE] Session {session_id} connected", file=sys.stderr, flush=True)

    try:
        while True:
            try:
                data = await asyncio.wait_for(session.queue.get(), timeout=30.0)
                await session.send_event(data, event="message")
            except asyncio.TimeoutError:
                await response.write(b": keepalive\n\n")
    except (ConnectionResetError, ConnectionAbortedError, asyncio.CancelledError):
        pass
    finally:
        sessions.pop(session_id, None)
        print(f"[SSE] Session {session_id} disconnected", file=sys.stderr, flush=True)

    return response


async def handle_messages(request: web.Request) -> web.Response:
    session_id = request.query.get("sessionId")
    if not session_id or session_id not in sessions:
        return web.json_response({"error": "Invalid or missing sessionId"}, status=400)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        return web.json_response({"error": "Invalid JSON"}, status=400)

    response_msg = handle_message(body)
    if response_msg is not None:
        await sessions[session_id].queue.put(json.dumps(response_msg))

    return web.Response(status=202, text="Accepted")


async def handle_options(request: web.Request) -> web.Response:
    return web.Response(status=200, headers={
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    })


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/sse", handle_sse)
    app.router.add_post("/messages", handle_messages)
    app.router.add_options("/messages", handle_options)
    app.router.add_options("/sse", handle_options)
    return app


def main():
    port = int(os.environ.get("PORT", 8080))
    host = os.environ.get("HOST", "0.0.0.0")

    print(f"🟢 {SERVER_NAME} v{SERVER_VERSION} (HTTP/SSE)", file=sys.stderr)
    print(f"   Listening on {host}:{port}", file=sys.stderr)
    print(f"   API Key: {'configured ✓' if crm.api_key else '⚠️  NOT SET'}", file=sys.stderr)

    app = create_app()
    web.run_app(app, host=host, port=port, print=None)


if __name__ == "__main__":
    main()
