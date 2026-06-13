"""WebSocket endpoint streaming live telemetry frames to the browser.

On connect, the client is back-filled with the cached rolling window so charts
render immediately, then receives every new frame as the engine broadcasts it.
"""
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


@router.websocket("/ws/telemetry")
async def telemetry_ws(ws: WebSocket) -> None:
    manager = ws.app.state.ws
    redis = ws.app.state.redis
    await manager.connect(ws)
    try:
        backfill = await redis.window(limit=200)
        if backfill:
            await ws.send_json({"type": "backfill", "samples": backfill})
        # Keep the socket open; frames are pushed by the broadcast callback.
        while True:
            await ws.receive_text()  # ping/keepalive from client, ignored
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(ws)
