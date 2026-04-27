from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, EmailStr

from app.schemas.common import NotificationTypeEnum, PaginatedResponse


class NotificationCreate(BaseModel):
    notification_type: str = Field(...)
    recipient: str = Field(..., min_length=1)
    subject: Optional[str] = None
    content: str = Field(..., min_length=1)
    content_type: str = Field(default="text")
    task_run_id: Optional[int] = None
    workflow_run_id: Optional[int] = None
    task_name: Optional[str] = None
    scheduled_at: Optional[datetime] = None


class NotificationResponse(BaseModel):
    id: int
    notification_type: str
    status: str
    recipient: str
    subject: Optional[str]
    content: str
    content_type: str
    task_run_id: Optional[int]
    workflow_run_id: Optional[int]
    task_name: Optional[str]
    error_message: Optional[str]
    retry_count: int
    max_retries: int
    scheduled_at: Optional[datetime]
    sent_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationListResponse(PaginatedResponse[NotificationResponse]):
    pass


class TestNotificationRequest(BaseModel):
    notification_type: str = Field(...)
    recipient: str = Field(..., min_length=1)
    test_message: str = Field(default="这是一条测试通知消息")
