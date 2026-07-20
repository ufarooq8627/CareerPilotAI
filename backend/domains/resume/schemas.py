from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ResumeUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_path: str
    created_at: datetime




class ResumeDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_path: str
    extracted_text: str | None = None
    created_at: datetime
    updated_at: datetime


class ResumeSummary(BaseModel):
    id: str
    filename: str
    file_type: str
    created_at: datetime
