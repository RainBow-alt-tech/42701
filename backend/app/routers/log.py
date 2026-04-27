from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.database import get_db
from app.models.log import TaskLog
from app.schemas.log import (
    TaskLogResponse, TaskLogListResponse, TaskLogFilter
)
from app.schemas.common import APIResponse

router = APIRouter()


@router.get("", response_model=APIResponse[TaskLogListResponse])
async def list_logs(
    task_id: Optional[int] = Query(None, ge=1),
    task_run_id: Optional[int] = Query(None, ge=1),
    workflow_run_id: Optional[int] = Query(None, ge=1),
    level: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    query = select(TaskLog)
    
    conditions = []
    if task_id:
        conditions.append(TaskLog.task_id == task_id)
    if task_run_id:
        conditions.append(TaskLog.task_run_id == task_run_id)
    if workflow_run_id:
        conditions.append(TaskLog.workflow_run_id == workflow_run_id)
    if level:
        conditions.append(TaskLog.level == level.lower())
    if keyword:
        conditions.append(
            (TaskLog.message.contains(keyword)) |
            (TaskLog.details.contains(keyword))
        )
    
    if conditions:
        query = query.where(and_(*conditions))
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(TaskLog.timestamp.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    logs = result.scalars().all()
    
    return APIResponse(data=TaskLogListResponse(
        items=[TaskLogResponse.model_validate(l) for l in logs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{log_id}", response_model=APIResponse[TaskLogResponse])
async def get_log(
    log_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(TaskLog).where(TaskLog.id == log_id)
    result = await db.execute(query)
    log = result.scalar_one_or_none()
    
    if not log:
        raise HTTPException(status_code=404, detail="日志不存在")
    
    return APIResponse(data=TaskLogResponse.model_validate(log))


@router.get("/task-run/{task_run_id}", response_model=APIResponse[list[TaskLogResponse]])
async def get_task_run_logs(
    task_run_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
    level: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(TaskLog).where(TaskLog.task_run_id == task_run_id)
    
    if level:
        query = query.where(TaskLog.level == level.lower())
    
    query = query.order_by(TaskLog.timestamp.asc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    logs = result.scalars().all()
    
    return APIResponse(data=[TaskLogResponse.model_validate(l) for l in logs])


@router.delete("/clean", response_model=APIResponse[int])
async def clean_old_logs(
    days: int = Query(default=30, ge=1),
    db: AsyncSession = Depends(get_db)
):
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    count_query = select(func.count()).where(TaskLog.timestamp < cutoff_date)
    count_result = await db.execute(count_query)
    delete_count = count_result.scalar_one()
    
    from sqlalchemy import delete
    delete_stmt = delete(TaskLog).where(TaskLog.timestamp < cutoff_date)
    await db.execute(delete_stmt)
    await db.commit()
    
    return APIResponse(data=delete_count, message=f"已删除 {delete_count} 条旧日志")
