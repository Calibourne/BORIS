"""WebSocket observation room — real-time event collaboration."""

import json
import time
import uuid

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import get_ws_user
from app.db.models import Event, Observation, Project, User
from app.db.session import get_db

router = APIRouter()


def now_us() -> int:
    return time.time_ns() // 1000


def _event_dict(e: Event) -> dict:
    return {
        "id": e.id,
        "observation_id": e.observation_id,
        "time_s": str(e.time_s),
        "subject_name": e.subject_name,
        "behavior_code": e.behavior_code,
        "modifiers": e.modifiers,
        "comment": e.comment,
        "server_ts": e.server_ts,
    }


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = {}

    async def connect(self, obs_id: str, ws: WebSocket) -> None:
        if obs_id not in self._rooms:
            self._rooms[obs_id] = set()
        self._rooms[obs_id].add(ws)

    def disconnect(self, obs_id: str, ws: WebSocket) -> None:
        room = self._rooms.get(obs_id)
        if room:
            room.discard(ws)
            if not room:
                del self._rooms[obs_id]

    async def broadcast(self, obs_id: str, message: dict, exclude: WebSocket | None = None) -> None:
        room = self._rooms.get(obs_id, set())
        dead: list[WebSocket] = []
        for ws in list(room):
            if ws is exclude:
                continue
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                dead.append(ws)
        for ws in dead:
            room.discard(ws)


manager = ConnectionManager()


@router.websocket("/observations/{obs_id}")
async def observation_ws(
    obs_id: str,
    websocket: WebSocket,
    user: User = Depends(get_ws_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    # Verify observation belongs to user's team
    result = await db.execute(
        select(Observation, Project)
        .join(Project, Project.id == Observation.project_id)
        .where(Observation.id == obs_id)
    )
    row = result.one_or_none()
    if row is None or row.Project.team_id != user.team_id:
        await websocket.accept()
        await websocket.close(code=4003)
        return

    await websocket.accept()
    await manager.connect(obs_id, websocket)

    # Initial sync — all non-deleted events
    ev_result = await db.execute(
        select(Event).where(Event.observation_id == obs_id, Event.is_deleted.is_(False)).order_by(Event.time_s)
    )
    await websocket.send_text(json.dumps({"type": "sync_response", "events": [_event_dict(e) for e in ev_result.scalars().all()]}))

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({"type": "error", "detail": "Invalid JSON"}))
                continue

            msg_type = msg.get("type")

            if msg_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))

            elif msg_type == "sync_request":
                since_ts = int(msg.get("since_ts", 0))
                sync_result = await db.execute(
                    select(Event).where(Event.observation_id == obs_id, Event.server_ts > since_ts).order_by(Event.time_s)
                )
                await websocket.send_text(
                    json.dumps({"type": "sync_response", "events": [_event_dict(e) for e in sync_result.scalars().all()]})
                )

            elif msg_type == "event_create":
                data = msg.get("data", {})
                try:
                    event = Event(
                        id=str(uuid.uuid4()),
                        observation_id=obs_id,
                        time_s=data["time_s"],
                        subject_name=data.get("subject_name", ""),
                        behavior_code=data["behavior_code"],
                        modifiers=data.get("modifiers", ""),
                        comment=data.get("comment", ""),
                        server_ts=now_us(),
                    )
                    db.add(event)
                    await db.commit()
                    await db.refresh(event)
                except Exception as exc:
                    await websocket.send_text(json.dumps({"type": "error", "detail": str(exc)}))
                    continue
                await manager.broadcast(obs_id, {"type": "event_created", "event": _event_dict(event)})

            elif msg_type == "event_update":
                data = msg.get("data", {})
                event_id = data.get("id")
                if not event_id:
                    await websocket.send_text(json.dumps({"type": "error", "detail": "Missing event id"}))
                    continue
                ev_r = await db.execute(select(Event).where(Event.id == event_id, Event.observation_id == obs_id))
                event = ev_r.scalar_one_or_none()
                if event is None:
                    await websocket.send_text(json.dumps({"type": "error", "detail": "Event not found"}))
                    continue
                for field in ("time_s", "behavior_code", "subject_name", "modifiers", "comment"):
                    if field in data:
                        setattr(event, field, data[field])
                event.server_ts = now_us()
                await db.commit()
                await db.refresh(event)
                await manager.broadcast(obs_id, {"type": "event_updated", "event": _event_dict(event)})

            elif msg_type == "event_delete":
                data = msg.get("data", {})
                event_id = data.get("id")
                if not event_id:
                    await websocket.send_text(json.dumps({"type": "error", "detail": "Missing event id"}))
                    continue
                ev_r = await db.execute(select(Event).where(Event.id == event_id, Event.observation_id == obs_id))
                event = ev_r.scalar_one_or_none()
                if event is None:
                    await websocket.send_text(json.dumps({"type": "error", "detail": "Event not found"}))
                    continue
                event.is_deleted = True
                event.server_ts = now_us()
                await db.commit()
                await manager.broadcast(obs_id, {"type": "event_deleted", "event_id": event_id, "server_ts": event.server_ts})

            else:
                await websocket.send_text(json.dumps({"type": "error", "detail": f"Unknown message type: {msg_type}"}))

    except WebSocketDisconnect:
        manager.disconnect(obs_id, websocket)
