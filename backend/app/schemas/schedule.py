from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.schemas.common import ScheduleTypeEnum, PaginatedResponse


class ScheduleCreate(BaseModel):
    task_id: int = Field(..., ge=1)
    workflow_id: Optional[int] = None
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    schedule_type: str = Field(default=ScheduleTypeEnum.CRON)
    cron_expression: Optional[str] = None
    interval_seconds: Optional[int] = Field(None, ge=1)
    specific_time: Optional[datetime] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: bool = True
    max_runs: Optional[int] = Field(None, ge=1)
    input_params: Optional[Dict[str, Any]] = None


class ScheduleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    schedule_type: Optional[str] = None
    cron_expression: Optional[str] = None
    interval_seconds: Optional[int] = Field(None, ge=1)
    specific_time: Optional[datetime] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None
    max_runs: Optional[int] = Field(None, ge=1)
    input_params: Optional[Dict[str, Any]] = None


class ScheduleResponse(BaseModel):
    id: int
    task_id: int
    workflow_id: Optional[int]
    name: str
    description: Optional[str]
    schedule_type: str
    cron_expression: Optional[str]
    interval_seconds: Optional[int]
    specific_time: Optional[datetime]
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    is_active: bool
    max_runs: Optional[int]
    current_run_count: int
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    input_params: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScheduleListResponse(PaginatedResponse[ScheduleResponse]):
    pass
