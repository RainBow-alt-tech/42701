from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from app.schemas.common import TaskStatusEnum, TaskTypeEnum, PaginatedResponse


class TaskStepCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    step_order: int = Field(..., ge=1)
    step_type: str = Field(..., min_length=1, max_length=50)
    config: Optional[Dict[str, Any]] = None
    condition: Optional[str] = None
    error_handling: str = Field(default="stop", pattern="^(stop|continue|retry)$")


class TaskStepResponse(BaseModel):
    id: int
    task_id: int
    name: str
    step_order: int
    step_type: str
    config: Optional[Dict[str, Any]]
    condition: Optional[str]
    error_handling: str
    created_at: datetime

    class Config:
        from_attributes = True


class TaskCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    task_type: str = Field(default=TaskTypeEnum.SCRIPT)
    is_active: bool = True
    timeout: int = Field(default=3600, ge=1)
    max_retries: int = Field(default=3, ge=0)
    config: Optional[Dict[str, Any]] = None
    steps: Optional[List[TaskStepCreate]] = None


class TaskUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    task_type: Optional[str] = None
    is_active: Optional[bool] = None
    timeout: Optional[int] = Field(None, ge=1)
    max_retries: Optional[int] = Field(None, ge=0)
    config: Optional[Dict[str, Any]] = None


class TaskResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    task_type: str
    is_active: bool
    timeout: int
    max_retries: int
    config: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    steps: List[TaskStepResponse] = []

    class Config:
        from_attributes = True


class TaskListResponse(PaginatedResponse[TaskResponse]):
    pass


class TaskRunCreate(BaseModel):
    input_params: Optional[Dict[str, Any]] = None
    trigger_type: str = Field(default="manual")


class TaskRunResponse(BaseModel):
    id: int
    task_id: int
    task_name: str
    celery_task_id: Optional[str]
    status: str
    trigger_type: str
    input_params: Optional[Dict[str, Any]]
    output: Optional[Dict[str, Any]]
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    retry_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class TaskRunListResponse(PaginatedResponse[TaskRunResponse]):
    pass
