from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.schedule import Schedule
from app.models.task import Task
from app.schemas.schedule import (
    ScheduleCreate, ScheduleUpdate, ScheduleResponse, ScheduleListResponse
)
from app.schemas.common import APIResponse

router = APIRouter()


@router.post("", response_model=APIResponse[ScheduleResponse])
async def create_schedule(
    schedule_data: ScheduleCreate,
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).where(Task.id == schedule_data.task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="关联任务不存在")
    
    schedule = Schedule(
        task_id=schedule_data.task_id,
        workflow_id=schedule_data.workflow_id,
        name=schedule_data.name,
        description=schedule_data.description,
        schedule_type=schedule_data.schedule_type,
        cron_expression=schedule_data.cron_expression,
        interval_seconds=schedule_data.interval_seconds,
        specific_time=schedule_data.specific_time,
        start_date=schedule_data.start_date,
        end_date=schedule_data.end_date,
        is_active=schedule_data.is_active,
        max_runs=schedule_data.max_runs,
        input_params=schedule_data.input_params
    )
    
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    
    return APIResponse(data=ScheduleResponse.model_validate(schedule))


@router.get("", response_model=APIResponse[ScheduleListResponse])
async def list_schedules(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    task_id: Optional[int] = Query(None, ge=1),
    is_active: Optional[bool] = None,
    schedule_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Schedule).options(selectinload(Schedule.task))
    
    if task_id:
        query = query.where(Schedule.task_id == task_id)
    if is_active is not None:
        query = query.where(Schedule.is_active == is_active)
    if schedule_type:
        query = query.where(Schedule.schedule_type == schedule_type)
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(Schedule.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    schedules = result.scalars().all()
    
    return APIResponse(data=ScheduleListResponse(
        items=[ScheduleResponse.model_validate(s) for s in schedules],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{schedule_id}", response_model=APIResponse[ScheduleResponse])
async def get_schedule(
    schedule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    
    return APIResponse(data=ScheduleResponse.model_validate(schedule))


@router.put("/{schedule_id}", response_model=APIResponse[ScheduleResponse])
async def update_schedule(
    schedule_id: int,
    schedule_data: ScheduleUpdate,
    db: AsyncSession = Depends(get_db)
):
    query = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    
    update_data = schedule_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(schedule, key, value)
    
    await db.commit()
    await db.refresh(schedule)
    
    return APIResponse(data=ScheduleResponse.model_validate(schedule))


@router.delete("/{schedule_id}", response_model=APIResponse[bool])
async def delete_schedule(
    schedule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    
    await db.delete(schedule)
    await db.commit()
    
    return APIResponse(data=True, message="定时任务已删除")


@router.post("/{schedule_id}/enable", response_model=APIResponse[ScheduleResponse])
async def enable_schedule(
    schedule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    
    schedule.is_active = True
    await db.commit()
    await db.refresh(schedule)
    
    return APIResponse(data=ScheduleResponse.model_validate(schedule), message="定时任务已启用")


@router.post("/{schedule_id}/disable", response_model=APIResponse[ScheduleResponse])
async def disable_schedule(
    schedule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    
    schedule.is_active = False
    await db.commit()
    await db.refresh(schedule)
    
    return APIResponse(data=ScheduleResponse.model_validate(schedule), message="定时任务已禁用")
