from datetime import datetime
from pydantic import BaseModel


class ObservationCreate(BaseModel):
    obs_key: str
    description: str = ""
    obs_type: str = "MEDIA"
    time_offset: str = "0"  # string to preserve decimal precision
    independent_variables: dict = {}


class ObservationUpdate(BaseModel):
    obs_key: str | None = None
    description: str | None = None
    time_offset: str | None = None
    independent_variables: dict | None = None


class ObservationResponse(BaseModel):
    id: str
    project_id: str
    obs_key: str
    description: str
    obs_type: str
    time_offset: str
    independent_variables: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Events — time_s transmitted as string to avoid float precision loss
# ---------------------------------------------------------------------------


class EventCreate(BaseModel):
    time_s: str  # decimal string e.g. "12.345000"
    subject_name: str = ""
    behavior_code: str
    modifiers: str = ""
    comment: str = ""


class EventUpdate(BaseModel):
    time_s: str | None = None
    subject_name: str | None = None
    behavior_code: str | None = None
    modifiers: str | None = None
    comment: str | None = None


class EventResponse(BaseModel):
    id: str
    observation_id: str
    time_s: str  # always returned as string
    subject_name: str
    behavior_code: str
    modifiers: str
    comment: str
    server_ts: int

    model_config = {"from_attributes": True}
