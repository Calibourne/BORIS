"""Project CRUD + .boris import/export."""

import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.deps import get_current_user
from app.db.models import Behavior, Observation, Project, Subject, User
from app.db.session import get_db
from app.schemas.project import (
    BehaviorCreate,
    BehaviorResponse,
    ProjectCreate,
    ProjectDetailResponse,
    ProjectResponse,
    ProjectUpdate,
    SubjectCreate,
    SubjectResponse,
)

router = APIRouter()


def _require_team(user: User) -> str:
    if not user.team_id:
        raise HTTPException(status_code=400, detail="User must belong to a team to access projects")
    return user.team_id


async def _get_project(project_id: str, team_id: str, db: AsyncSession) -> Project:
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.behaviors), selectinload(Project.subjects))
        .where(Project.id == project_id, Project.team_id == team_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectResponse])
async def list_projects(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    result = await db.execute(select(Project).where(Project.team_id == team_id).order_by(Project.updated_at.desc()))
    return result.scalars().all()


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(body: ProjectCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    project = Project(team_id=team_id, **body.model_dump())
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(project_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    return await _get_project(project_id, team_id, db)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, body: ProjectUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    project = await _get_project(project_id, team_id, db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    project = await _get_project(project_id, team_id, db)
    await db.delete(project)
    await db.commit()


# ---------------------------------------------------------------------------
# Behaviors
# ---------------------------------------------------------------------------


@router.post("/{project_id}/behaviors", response_model=BehaviorResponse, status_code=status.HTTP_201_CREATED)
async def add_behavior(project_id: str, body: BehaviorCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project(project_id, team_id, db)
    behavior = Behavior(project_id=project_id, **body.model_dump())
    db.add(behavior)
    await db.commit()
    await db.refresh(behavior)
    return behavior


@router.delete("/{project_id}/behaviors/{behavior_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_behavior(project_id: str, behavior_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project(project_id, team_id, db)
    result = await db.execute(select(Behavior).where(Behavior.id == behavior_id, Behavior.project_id == project_id))
    behavior = result.scalar_one_or_none()
    if not behavior:
        raise HTTPException(status_code=404, detail="Behavior not found")
    await db.delete(behavior)
    await db.commit()


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------


@router.post("/{project_id}/subjects", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
async def add_subject(project_id: str, body: SubjectCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project(project_id, team_id, db)
    subject = Subject(project_id=project_id, **body.model_dump())
    db.add(subject)
    await db.commit()
    await db.refresh(subject)
    return subject


@router.delete("/{project_id}/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject(project_id: str, subject_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    team_id = _require_team(current_user)
    await _get_project(project_id, team_id, db)
    result = await db.execute(select(Subject).where(Subject.id == subject_id, Subject.project_id == project_id))
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    await db.delete(subject)
    await db.commit()


# ---------------------------------------------------------------------------
# .boris import / export
# ---------------------------------------------------------------------------


@router.post("/{project_id}/import", response_model=ProjectDetailResponse)
async def import_boris(project_id: str, file: UploadFile, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Replace project ethogram + subjects from an uploaded .boris JSON file. Observations are preserved."""
    team_id = _require_team(current_user)
    project = await _get_project(project_id, team_id, db)

    raw = await file.read()
    try:
        pj = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in .boris file")

    project.name = pj.get("project_name", project.name)
    project.description = pj.get("project_description", project.description)
    project.date = pj.get("project_date", project.date)
    project.time_format = pj.get("time_format", project.time_format)
    project.format_version = pj.get("format_version", project.format_version)

    for b in list(project.behaviors):
        await db.delete(b)
    await db.flush()

    for idx, bdata in pj.get("ethogram", {}).items():
        excluded_raw = bdata.get("excluded", "")
        excluded_str = ",".join(excluded_raw) if isinstance(excluded_raw, list) else (excluded_raw or "")
        db.add(
            Behavior(
                project_id=project.id,
                code=bdata.get("code", ""),
                name=bdata.get("name", bdata.get("code", "")),
                behavior_type=bdata.get("type", "POINT EVENT"),
                description=bdata.get("description", ""),
                category=bdata.get("category", ""),
                color=bdata.get("color", ""),
                modifiers=json.dumps(bdata.get("modifiers", {})),
                excluded=excluded_str,
                sort_index=int(idx),
            )
        )

    for s in list(project.subjects):
        await db.delete(s)
    await db.flush()

    for idx, sdata in pj.get("subjects_def", {}).items():
        db.add(Subject(project_id=project.id, name=sdata.get("name", ""), description=sdata.get("description", ""), key=sdata.get("key", ""), sort_index=int(idx)))

    await db.commit()
    return await _get_project(project_id, team_id, db)


@router.get("/{project_id}/export")
async def export_boris(project_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Export project as .boris JSON (BORIS native format)."""
    team_id = _require_team(current_user)
    result = await db.execute(
        select(Project)
        .options(
            selectinload(Project.behaviors),
            selectinload(Project.subjects),
            selectinload(Project.observations).selectinload(Observation.events),
        )
        .where(Project.id == project_id, Project.team_id == team_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    ethogram = {}
    for b in sorted(project.behaviors, key=lambda x: x.sort_index):
        ethogram[str(b.sort_index)] = {
            "code": b.code,
            "name": b.name,
            "type": b.behavior_type,
            "description": b.description,
            "category": b.category,
            "color": b.color,
            "modifiers": json.loads(b.modifiers) if b.modifiers else {},
            "excluded": b.excluded.split(",") if b.excluded else [],
        }

    subjects_def = {str(s.sort_index): {"name": s.name, "description": s.description, "key": s.key} for s in sorted(project.subjects, key=lambda x: x.sort_index)}

    observations = {}
    for obs in project.observations:
        events_sorted = sorted((e for e in obs.events if not e.is_deleted), key=lambda e: float(e.time_s))
        observations[obs.obs_key] = {
            "type": obs.obs_type,
            "description": obs.description,
            "time offset": str(obs.time_offset),
            "time offset second": "0",
            "events": [[str(e.time_s), e.subject_name, e.behavior_code, e.modifiers, e.comment] for e in events_sorted],
        }

    pj = {
        "format_version": project.format_version,
        "project_name": project.name,
        "project_date": project.date,
        "project_description": project.description,
        "time_format": project.time_format,
        "ethogram": ethogram,
        "subjects_def": subjects_def,
        "observations": observations,
        "coding_map": {},
        "behavioral_categories": [],
        "converters": {},
        "independent_variables": {},
    }

    return JSONResponse(content=pj, headers={"Content-Disposition": f'attachment; filename="{project.name}.boris"'})
