"""Observation CRUD."""

import json
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import get_current_user
from app.db.models import Observation, Project, User
from app.db.session import get_db
from app.schemas.observation import ObservationCreate, ObservationResponse, ObservationUpdate

router = APIRouter()


async def _get_project_for_team(project_id: str, team_id: str, db: AsyncSession) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id, Project.team_id == team_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _require_team(user: User) -> str:
    if not user.team_id:
        raise HTTPException(status_code=400, detail="User must belong to a team")
    return user.team_id


@router.get("/projects/{project_id}/observations", response_model=list[ObservationResponse])
async def list_observations(project_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project_for_team(project_id, team_id, db)
    result = await db.execute(select(Observation).where(Observation.project_id == project_id).order_by(Observation.created_at))
    return result.scalars().all()


@router.post("/projects/{project_id}/observations", response_model=ObservationResponse, status_code=status.HTTP_201_CREATED)
async def create_observation(project_id: str, body: ObservationCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project_for_team(project_id, team_id, db)
    obs = Observation(
        project_id=project_id,
        obs_key=body.obs_key,
        description=body.description,
        obs_type=body.obs_type,
        time_offset=Decimal(body.time_offset),
        independent_variables=json.dumps(body.independent_variables),
    )
    db.add(obs)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail=f"Observation key '{body.obs_key}' already exists in this project")
    await db.refresh(obs)
    return obs


@router.get("/projects/{project_id}/observations/{obs_id}", response_model=ObservationResponse)
async def get_observation(project_id: str, obs_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project_for_team(project_id, team_id, db)
    result = await db.execute(select(Observation).where(Observation.id == obs_id, Observation.project_id == project_id))
    obs = result.scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")
    return obs


@router.put("/projects/{project_id}/observations/{obs_id}", response_model=ObservationResponse)
async def update_observation(project_id: str, obs_id: str, body: ObservationUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project_for_team(project_id, team_id, db)
    result = await db.execute(select(Observation).where(Observation.id == obs_id, Observation.project_id == project_id))
    obs = result.scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")
    data = body.model_dump(exclude_unset=True)
    if "time_offset" in data:
        obs.time_offset = Decimal(data.pop("time_offset"))
    if "independent_variables" in data:
        obs.independent_variables = json.dumps(data.pop("independent_variables"))
    for field, value in data.items():
        setattr(obs, field, value)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Observation key already exists in this project")
    await db.refresh(obs)
    return obs


@router.delete("/projects/{project_id}/observations/{obs_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_observation(project_id: str, obs_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project_for_team(project_id, team_id, db)
    result = await db.execute(select(Observation).where(Observation.id == obs_id, Observation.project_id == project_id))
    obs = result.scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")
    await db.delete(obs)
    await db.commit()
