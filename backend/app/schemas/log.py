from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.common import LogLevelEnum, PaginatedResponse, PaginationParams


class TaskLogResponse(BaseModel):
    id: int
    task_id: Optional[int]
    task_run_id: Optional[int]
    workflow_run_id: Optional[int]
    step_name: Optional[str]
    step_order: Optional[int]
    level: str
    message: str
    details: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


class TaskLogListResponse(PaginatedResponse[TaskLogResponse]):
    pass


class TaskLogFilter(PaginationParams):
    task_id: Optional[int] = Field(None, ge=1)
    task_run_id: Optional[int] = Field(None, ge=1)
    workflow_run_id: Optional[int] = Field(None, ge=1)
    level: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    keyword: Optional[str] = None
