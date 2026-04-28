from typing import Generic, List, Optional, TypeVar, Any
from pydantic import BaseModel, Field
from pydantic.generics import GenericModel


T = TypeVar("T")


class APIResponse(GenericModel, Generic[T]):
    code: int = 200
    message: str = "success"
    data: Optional[T] = None


class PaginationParams(BaseModel):
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")


class PaginatedResponse(GenericModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class TaskStatusEnum(str):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class TaskTypeEnum(str):
    SCRIPT = "script"
    HTTP_REQUEST = "http_request"
    WORKFLOW = "workflow"
    SCHEDULED = "scheduled"


class ScheduleTypeEnum(str):
    CRON = "cron"
    INTERVAL = "interval"
    ONCE = "once"


class NotificationTypeEnum(str):
    EMAIL = "email"
    DINGTALK = "dingtalk"
    WECHAT = "wechat"


class LogLevelEnum(str):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
