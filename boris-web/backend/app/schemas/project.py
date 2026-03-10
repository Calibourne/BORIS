from datetime import datetime
from pydantic import BaseModel


class BehaviorBase(BaseModel):
    code: str
    name: str
    behavior_type: str = "POINT EVENT"
    description: str = ""
    category: str = ""
    color: str = ""
    modifiers: str = "{}"
    excluded: str = ""
    sort_index: int = 0


class BehaviorCreate(BehaviorBase):
    pass


class BehaviorResponse(BehaviorBase):
    id: str
    project_id: str

    model_config = {"from_attributes": True}


class SubjectBase(BaseModel):
    name: str
    description: str = ""
    key: str = ""
    sort_index: int = 0


class SubjectCreate(SubjectBase):
    pass


class SubjectResponse(SubjectBase):
    id: str
    project_id: str

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    name: str
    description: str = ""
    date: str = ""
    time_format: str = "hh:mm:ss"


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    date: str | None = None
    time_format: str | None = None


class ProjectResponse(BaseModel):
    id: str
    team_id: str
    name: str
    description: str
    date: str
    time_format: str
    format_version: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetailResponse(ProjectResponse):
    behaviors: list[BehaviorResponse] = []
    subjects: list[SubjectResponse] = []
