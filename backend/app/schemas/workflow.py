from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse


class WorkflowStepCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    step_order: int = Field(..., ge=1)
    step_type: str = Field(..., min_length=1, max_length=50)
    target_task_id: Optional[int] = None
    target_workflow_id: Optional[int] = None
    config: Optional[Dict[str, Any]] = None
    input_mapping: Optional[Dict[str, str]] = None
    output_mapping: Optional[Dict[str, str]] = None
    condition: Optional[str] = None
    loop_config: Optional[Dict[str, Any]] = None
    error_handling: str = Field(default="stop", pattern="^(stop|continue|retry)$")
    timeout: Optional[int] = Field(None, ge=1)


class WorkflowStepResponse(BaseModel):
    id: int
    workflow_id: int
    name: str
    step_order: int
    step_type: str
    target_task_id: Optional[int]
    target_workflow_id: Optional[int]
    config: Optional[Dict[str, Any]]
    input_mapping: Optional[Dict[str, str]]
    output_mapping: Optional[Dict[str, str]]
    condition: Optional[str]
    loop_config: Optional[Dict[str, Any]]
    error_handling: str
    timeout: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: bool = True
    timeout: int = Field(default=7200, ge=1)
    max_retries: int = Field(default=0, ge=0)
    variables: Optional[Dict[str, Any]] = None
    steps: Optional[List[WorkflowStepCreate]] = None


class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    timeout: Optional[int] = Field(None, ge=1)
    max_retries: Optional[int] = Field(None, ge=0)
    variables: Optional[Dict[str, Any]] = None


class WorkflowResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_active: bool
    timeout: int
    max_retries: int
    variables: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    steps: List[WorkflowStepResponse] = []

    class Config:
        from_attributes = True


class WorkflowListResponse(PaginatedResponse[WorkflowResponse]):
    pass


class WorkflowRunCreate(BaseModel):
    input_params: Optional[Dict[str, Any]] = None
    trigger_type: str = Field(default="manual")


class WorkflowRunResponse(BaseModel):
    id: int
    workflow_id: int
    workflow_name: str
    celery_task_id: Optional[str]
    status: str
    trigger_type: str
    input_params: Optional[Dict[str, Any]]
    output: Optional[Dict[str, Any]]
    error_message: Optional[str]
    variables: Optional[Dict[str, Any]]
    step_results: Optional[Dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True
