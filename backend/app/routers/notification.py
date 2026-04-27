from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.notification import Notification, NotificationStatus, NotificationType
from app.schemas.notification import (
    NotificationCreate, NotificationResponse, NotificationListResponse,
    TestNotificationRequest
)
from app.schemas.common import APIResponse

router = APIRouter()


@router.post("", response_model=APIResponse[NotificationResponse])
async def create_notification(
    notification_data: NotificationCreate,
    db: AsyncSession = Depends(get_db)
):
    notification = Notification(
        notification_type=notification_data.notification_type,
        status=NotificationStatus.PENDING.value,
        recipient=notification_data.recipient,
        subject=notification_data.subject,
        content=notification_data.content,
        content_type=notification_data.content_type,
        task_run_id=notification_data.task_run_id,
        workflow_run_id=notification_data.workflow_run_id,
        task_name=notification_data.task_name,
        scheduled_at=notification_data.scheduled_at
    )
    
    db.add(notification)
    await db.commit()
    await db.refresh(notification)
    
    return APIResponse(data=NotificationResponse.model_validate(notification))


@router.get("", response_model=APIResponse[NotificationListResponse])
async def list_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    notification_type: Optional[str] = None,
    status: Optional[str] = None,
    task_run_id: Optional[int] = Query(None, ge=1),
    db: AsyncSession = Depends(get_db)
):
    query = select(Notification)
    
    if notification_type:
        query = query.where(Notification.notification_type == notification_type)
    if status:
        query = query.where(Notification.status == status)
    if task_run_id:
        query = query.where(Notification.task_run_id == task_run_id)
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(Notification.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    notifications = result.scalars().all()
    
    return APIResponse(data=NotificationListResponse(
        items=[NotificationResponse.model_validate(n) for n in notifications],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{notification_id}", response_model=APIResponse[NotificationResponse])
async def get_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Notification).where(Notification.id == notification_id)
    result = await db.execute(query)
    notification = result.scalar_one_or_none()
    
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    return APIResponse(data=NotificationResponse.model_validate(notification))


@router.delete("/{notification_id}", response_model=APIResponse[bool])
async def delete_notification(
    notification_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Notification).where(Notification.id == notification_id)
    result = await db.execute(query)
    notification = result.scalar_one_or_none()
    
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    await db.delete(notification)
    await db.commit()
    
    return APIResponse(data=True, message="通知已删除")


@router.post("/test", response_model=APIResponse[bool])
async def test_notification(
    test_data: TestNotificationRequest,
    db: AsyncSession = Depends(get_db)
):
    from app.services.notification_service import NotificationService
    
    notification_service = NotificationService(db)
    
    try:
        if test_data.notification_type == NotificationType.EMAIL.value:
            success = await notification_service.send_email(
                to_email=test_data.recipient,
                subject="PyFlow 测试邮件",
                content=test_data.test_message
            )
        elif test_data.notification_type == NotificationType.DINGTALK.value:
            success = await notification_service.send_dingtalk(
                webhook=test_data.recipient,
                message=test_data.test_message
            )
        elif test_data.notification_type == NotificationType.WECHAT.value:
            success = await notification_service.send_wechat(
                webhook=test_data.recipient,
                message=test_data.test_message
            )
        else:
            raise HTTPException(status_code=400, detail="不支持的通知类型")
        
        return APIResponse(data=success, message="测试通知发送成功" if success else "测试通知发送失败")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"发送失败: {str(e)}")
