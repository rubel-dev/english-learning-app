from datetime import datetime

from pydantic import BaseModel, ConfigDict
from uuid import UUID

class SpeakingSubmissionCreate(BaseModel):
    youtube_url: str
    is_global_published: bool

class SpeakingVideosResponse(BaseModel): 
    youtube_url:str
    speaking_challenge_id: UUID
    scenario: str
    is_global_published: bool
    submitted_at: datetime


class SpeakingSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    speaking_challenge_id: UUID
    youtube_url: str
    submitted_at: datetime
    is_global_published: bool
    
class SpeakingAvailabilityUpdate(BaseModel):
    is_available: bool
class SpeakingAvailabilityResponse(BaseModel):
    is_available_for_speaking: bool
class SpeakingCallResponse(BaseModel):
    id:UUID
    caller_id: UUID
    receiver_id: UUID
    status: str
    requested_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    model_config = ConfigDict(
        from_attributes=True
    )