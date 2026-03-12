"""Event CRUD with incremental sync support."""

import time

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import get_current_user
from app.db.models import Event, Observation, Project, User
from app.db.session import get_db
from app.schemas.observation import EventCreate, EventResponse, EventUpdate

router = APIRouter()


def _require_team(user: User) -> str:
    if not user.team_id:
        raise HTTPException(status_code=400, detail="User must belong to a team")
    return user.team_id


def _now_us() -> int:
    return time.time_ns() // 1000


def _event_response(e: Event) -> EventResponse:
    return EventResponse(
        id=e.id,
        observation_id=e.observation_id,
        time_s=str(e.time_s),
        subject_name=e.subject_name,
        behavior_code=e.behavior_code,
        modifiers=e.modifiers,
        comment=e.comment,
        server_ts=e.server_ts,
    )


async def _get_observation(obs_id: str, team_id: str, db: AsyncSession) -> Observation:
    result = await db.execute(
        select(Observation).join(Project, Project.id == Observation.project_id).where(Observation.id == obs_id, Project.team_id == team_id)
    )
    obs = result.scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")
    return obs


@router.get("/observations/{obs_id}/events", response_model=list[EventResponse])
async def list_events(
    obs_id: str,
    since_ts: int = Query(0, description="Return events with server_ts > since_ts (incremental sync)"),
    include_deleted: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_id = _require_team(current_user)
    await _get_observation(obs_id, team_id, db)
    q = select(Event).where(Event.observation_id == obs_id, Event.server_ts > since_ts)
    if not include_deleted:
        q = q.where(Event.is_deleted.is_(False))
    q = q.order_by(Event.time_s)
    result = await db.execute(q)
    return [_event_response(e) for e in result.scalars().all()]


@router.post("/observations/{obs_id}/events", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(obs_id: str, body: EventCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_observation(obs_id, team_id, db)
    event = Event(
        observation_id=obs_id,
        time_s=body.time_s,
        subject_name=body.subject_name,
        behavior_code=body.behavior_code,
        modifiers=body.modifiers,
        comment=body.comment,
        server_ts=_now_us(),
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return _event_response(event)


@router.put("/observations/{obs_id}/events/{event_id}", response_model=EventResponse)
async def update_event(obs_id: str, event_id: str, body: EventUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_observation(obs_id, team_id, db)
    result = await db.execute(select(Event).where(Event.id == event_id, Event.observation_id == obs_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(event, field, value)
    event.server_ts = _now_us()
    await db.commit()
    await db.refresh(event)
    return _event_response(event)


@router.delete("/observations/{obs_id}/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(obs_id: str, event_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_observation(obs_id, team_id, db)
    result = await db.execute(select(Event).where(Event.id == event_id, Event.observation_id == obs_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    event.is_deleted = True
    event.server_ts = _now_us()
    await db.commit()
