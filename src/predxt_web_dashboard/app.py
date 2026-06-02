from __future__ import annotations

import asyncio
from pathlib import Path
from dataclasses import asdict, is_dataclass
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from predxt import OrderBookState, build_venue_message, typed_event_from_message
from predxt.base import VenueMessage
from predxt.polymarket import PolymarketWsClient

app = FastAPI(
    title="predxt web dashboard",
    summary="Read-only prediction-market stream dashboard starter.",
)

_STATIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=_STATIC_DIR / "assets"), name="assets")


@app.get("/", response_model=None)
def index() -> FileResponse | dict[str, str]:
    index_path = _STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Run `npm run build` in frontend or use the Vite dev server."}


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "service": "predxt-web-dashboard",
        "status": "ok",
        "boundary": "read-only realtime ingestion; no execution; no financial advice",
        "streams": ["/ws/demo", "/ws/polymarket?asset_id=..."],
    }


@app.get("/api/demo/orderbook")
def demo_orderbook() -> dict[str, Any]:
    state = OrderBookState()
    for message in _demo_messages():
        state.apply(message)
    return {
        "best_bid": state.best_bid,
        "best_ask": state.best_ask,
        "book": state.snapshot(depth=10),
    }


@app.websocket("/ws/demo")
async def demo_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    state = OrderBookState()
    try:
        while True:
            for message in _demo_messages():
                await _send_dashboard_message(websocket, state, message)
                await asyncio.sleep(0.7)
    except WebSocketDisconnect:
        return


@app.websocket("/ws/polymarket")
async def polymarket_stream(websocket: WebSocket, asset_id: str) -> None:
    await websocket.accept()
    state = OrderBookState()
    client = PolymarketWsClient()
    try:
        await client.connect()
        await client.subscribe(["market"], {"assets_ids": [asset_id], "initial_dump": True})
        async for message in client.messages():
            await _send_dashboard_message(websocket, state, message)
    except WebSocketDisconnect:
        return
    finally:
        await client.close()


async def _send_dashboard_message(
    websocket: WebSocket,
    state: OrderBookState,
    message: VenueMessage,
) -> None:
    state.apply(message)
    typed_event = typed_event_from_message(message)
    await websocket.send_json(
        {
            "message": _message_payload(message),
            "typed_event": _dataclass_payload(typed_event),
            "book": state.snapshot(depth=10),
            "best_bid": state.best_bid,
            "best_ask": state.best_ask,
        }
    )


def _demo_messages() -> list[VenueMessage]:
    return [
        build_venue_message(
            venue="polymarket",
            timestamp_ms=1772279170115,
            raw_data={
                "type": "book",
                "market": "demo-election-market",
                "asset_id": "demo-yes",
                "bids": [
                    {"price": "0.48", "size": "120.5"},
                    {"price": "0.47", "size": "66"},
                    {"price": "0.46", "size": "240"},
                ],
                "asks": [
                    {"price": "0.51", "size": "98"},
                    {"price": "0.52", "size": "131"},
                    {"price": "0.53", "size": "75"},
                ],
            },
        ),
        build_venue_message(
            venue="polymarket",
            timestamp_ms=1772279178967,
            raw_data={
                "type": "price_change",
                "market": "demo-election-market",
                "asset_id": "demo-yes",
                "side": "BUY",
                "price": "0.49",
                "size": "180",
                "best_bid": "0.49",
                "best_ask": "0.51",
            },
        ),
        build_venue_message(
            venue="polymarket",
            timestamp_ms=1772279180788,
            raw_data={
                "type": "last_trade_price",
                "market": "demo-election-market",
                "asset_id": "demo-yes",
                "side": "BUY",
                "price": "0.50",
                "size": "25",
            },
        ),
    ]


def _message_payload(message: VenueMessage) -> dict[str, Any]:
    return {
        "venue": message.venue,
        "event_type": message.event_type,
        "market_id": message.market_id,
        "asset_id": message.asset_id,
        "timestamp_ms": message.timestamp_ms,
        "raw_data": message.raw_data,
    }


def _dataclass_payload(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    return None
