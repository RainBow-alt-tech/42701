from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.task import Task, TaskStep, TaskRun, TaskStatus
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse, TaskListResponse,
    TaskStepCreate, TaskStepResponse,
    TaskRunCreate, TaskRunResponse, TaskRunListResponse
)
from app.schemas.common import APIResponse, PaginationParams
from app.services.task_service import TaskService

router = APIRouter()


@router.post("", response_model=APIResponse[TaskResponse])
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    task_service = TaskService(db)
    task = await task_service.create_task(task_data)
    return APIResponse(data=TaskResponse.model_validate(task))


@router.get("", response_model=APIResponse[TaskListResponse])
async def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    task_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    keyword: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).options(selectinload(Task.steps))
    
    if task_type:
        query = query.where(Task.task_type == task_type)
    if is_active is not None:
        query = query.where(Task.is_active == is_active)
    if keyword:
        query = query.where(
            (Task.name.contains(keyword)) |
            (Task.description.contains(keyword))
        )
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(Task.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    return APIResponse(data=TaskListResponse(
        items=[TaskResponse.model_validate(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{task_id}", response_model=APIResponse[TaskResponse])
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).where(Task.id == task_id).options(selectinload(Task.steps))
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return APIResponse(data=TaskResponse.model_validate(task))


@router.put("/{task_id}", response_model=APIResponse[TaskResponse])
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: AsyncSession = Depends(get_db)
):
    task_service = TaskService(db)
    task = await task_service.update_task(task_id, task_data)
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return APIResponse(data=TaskResponse.model_validate(task))


@router.delete("/{task_id}", response_model=APIResponse[bool])
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    await db.delete(task)
    await db.commit()
    
    return APIResponse(data=True, message="任务已删除")


@router.post("/{task_id}/run", response_model=APIResponse[TaskRunResponse])
async def run_task(
    task_id: int,
    run_data: TaskRunCreate,
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if not task.is_active:
        raise HTTPException(status_code=400, detail="任务已禁用")
    
    task_service = TaskService(db)
    task_run = await task_service.run_task(task, run_data)
    
    return APIResponse(data=TaskRunResponse.model_validate(task_run), message="任务已提交执行")


@router.get("/{task_id}/runs", response_model=APIResponse[TaskRunListResponse])
async def list_task_runs(
    task_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Task).where(Task.id == task_id)
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    run_query = select(TaskRun).where(TaskRun.task_id == task_id)
    
    if status:
        run_query = run_query.where(TaskRun.status == status)
    
    count_query = select(func.count()).select_from(run_query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    run_query = run_query.order_by(TaskRun.created_at.desc())
    run_query = run_query.offset((page - 1) * page_size).limit(page_size)
    
    run_result = await db.execute(run_query)
    runs = run_result.scalars().all()
    
    return APIResponse(data=TaskRunListResponse(
        items=[TaskRunResponse.model_validate(r) for r in runs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/runs/{run_id}", response_model=APIResponse[TaskRunResponse])
async def get_task_run(
    run_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(TaskRun).where(TaskRun.id == run_id)
    result = await db.execute(query)
    task_run = result.scalar_one_or_none()
    
    if not task_run:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    
    return APIResponse(data=TaskRunResponse.model_validate(task_run))


@router.post("/runs/{run_id}/cancel", response_model=APIResponse[TaskRunResponse])
async def cancel_task_run(
    run_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(TaskRun).where(TaskRun.id == run_id)
    result = await db.execute(query)
    task_run = result.scalar_one_or_none()
    
    if not task_run:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    
    if task_run.status not in [TaskStatus.PENDING.value, TaskStatus.RUNNING.value]:
        raise HTTPException(status_code=400, detail="任务无法取消")
    
    task_run.status = TaskStatus.CANCELLED.value
    await db.commit()
    await db.refresh(task_run)
    
    return APIResponse(data=TaskRunResponse.model_validate(task_run), message="任务已取消")
