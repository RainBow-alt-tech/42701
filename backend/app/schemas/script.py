from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from app.schemas.common import PaginatedResponse


class ScriptCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    version: str = Field(default="1.0.0")
    module_name: Optional[str] = None
    entry_point: str = Field(default="main")
    parameters: Optional[Dict[str, Any]] = None
    variables: Optional[Dict[str, Any]] = None
    is_public: bool = False


class ScriptUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    version: Optional[str] = None
    module_name: Optional[str] = None
    entry_point: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    variables: Optional[Dict[str, Any]] = None
    is_public: Optional[bool] = None
    is_active: Optional[bool] = None


class ScriptResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    filename: str
    file_path: str
    file_size: int
    version: str
    module_name: Optional[str]
    entry_point: str
    parameters: Optional[Dict[str, Any]]
    variables: Optional[Dict[str, Any]]
    is_active: bool
    is_public: bool
    usage_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScriptListResponse(PaginatedResponse[ScriptResponse]):
    pass


class ScriptExecuteRequest(BaseModel):
    script_id: int = Field(..., ge=1)
    input_params: Optional[Dict[str, Any]] = None
    timeout: Optional[int] = Field(None, ge=1)


class ScriptVersionResponse(BaseModel):
    id: int
    script_id: int
    version: str
    filename: str
    file_path: str
    file_size: int
    module_name: Optional[str]
    entry_point: str
    parameters: Optional[Dict[str, Any]]
    variables: Optional[Dict[str, Any]]
    change_log: Optional[str]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ScriptVersionCompareResponse(BaseModel):
    success: bool
    version1: Optional[Dict[str, Any]] = None
    version2: Optional[Dict[str, Any]] = None
    diff: Optional[List[str]] = None
    differences: Optional[Dict[str, int]] = None
    error: Optional[str] = None
