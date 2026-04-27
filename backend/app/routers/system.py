from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from app.database import get_db
from app.models.task import Task, TaskRun, TaskStatus
from app.models.workflow import Workflow, WorkflowRun
from app.models.schedule import Schedule
from app.models.script import Script
from app.models.log import TaskLog
from app.schemas.common import APIResponse

router = APIRouter()


@router.get("/status", response_model=APIResponse[dict])
async def get_system_status():
    from app.config import settings
    
    return APIResponse(data={
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "debug": settings.DEBUG,
        "timestamp": datetime.utcnow().isoformat()
    })


@router.get("/stats", response_model=APIResponse[dict])
async def get_statistics(
    db: AsyncSession = Depends(get_db)
):
    today = datetime.utcnow().date()
    week_ago = today - timedelta(days=7)
    
    tasks_count = await db.execute(select(func.count()).select_from(Task))
    tasks_count = tasks_count.scalar_one()
    
    active_tasks = await db.execute(
        select(func.count()).select_from(Task).where(Task.is_active == True)
    )
    active_tasks = active_tasks.scalar_one()
    
    task_runs_count = await db.execute(select(func.count()).select_from(TaskRun))
    task_runs_count = task_runs_count.scalar_one()
    
    today_runs = await db.execute(
        select(func.count()).select_from(TaskRun).where(
            func.date(TaskRun.created_at) == today
        )
    )
    today_runs = today_runs.scalar_one()
    
    success_runs = await db.execute(
        select(func.count()).select_from(TaskRun).where(
            TaskRun.status == TaskStatus.SUCCESS.value
        )
    )
    success_runs = success_runs.scalar_one()
    
    failed_runs = await db.execute(
        select(func.count()).select_from(TaskRun).where(
            TaskRun.status == TaskStatus.FAILED.value
        )
    )
    failed_runs = failed_runs.scalar_one()
    
    running_runs = await db.execute(
        select(func.count()).select_from(TaskRun).where(
            TaskRun.status == TaskStatus.RUNNING.value
        )
    )
    running_runs = running_runs.scalar_one()
    
    workflows_count = await db.execute(select(func.count()).select_from(Workflow))
    workflows_count = workflows_count.scalar_one()
    
    schedules_count = await db.execute(select(func.count()).select_from(Schedule))
    schedules_count = schedules_count.scalar_one()
    
    active_schedules = await db.execute(
        select(func.count()).select_from(Schedule).where(Schedule.is_active == True)
    )
    active_schedules = active_schedules.scalar_one()
    
    scripts_count = await db.execute(select(func.count()).select_from(Script))
    scripts_count = scripts_count.scalar_one()
    
    active_scripts = await db.execute(
        select(func.count()).select_from(Script).where(Script.is_active == True)
    )
    active_scripts = active_scripts.scalar_one()
    
    logs_count = await db.execute(select(func.count()).select_from(TaskLog))
    logs_count = logs_count.scalar_one()
    
    success_rate = 0
    if task_runs_count > 0:
        success_rate = round((success_runs / task_runs_count) * 100, 2)
    
    return APIResponse(data={
        "tasks": {
            "total": tasks_count,
            "active": active_tasks,
            "total_runs": task_runs_count,
            "today_runs": today_runs,
            "success_runs": success_runs,
            "failed_runs": failed_runs,
            "running_runs": running_runs,
            "success_rate": success_rate
        },
        "workflows": {
            "total": workflows_count
        },
        "schedules": {
            "total": schedules_count,
            "active": active_schedules
        },
        "scripts": {
            "total": scripts_count,
            "active": active_scripts
        },
        "logs": {
            "total": logs_count
        }
    })


@router.get("/recent-runs", response_model=APIResponse[list[dict]])
async def get_recent_runs(
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy.orm import selectinload
    
    query = select(TaskRun).options(selectinload(TaskRun.task)).order_by(
        TaskRun.created_at.desc()
    ).limit(limit)
    
    result = await db.execute(query)
    runs = result.scalars().all()
    
    run_list = []
    for run in runs:
        run_list.append({
            "id": run.id,
            "task_id": run.task_id,
            "task_name": run.task_name,
            "status": run.status,
            "trigger_type": run.trigger_type,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "duration_seconds": run.duration_seconds,
            "created_at": run.created_at.isoformat()
        })
    
    return APIResponse(data=run_list)


@router.get("/health", response_model=APIResponse[dict])
async def health_check():
    from app.config import settings
    
    return APIResponse(data={
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.APP_VERSION
    })


@router.post("/clean-database", response_model=APIResponse[dict])
async def clean_database(
    keep_days: int = 30,
    db: AsyncSession = Depends(get_db)
):
    from datetime import datetime, timedelta
    from sqlalchemy import delete
    
    cutoff_date = datetime.utcnow() - timedelta(days=keep_days)
    
    logs_deleted = 0
    logs_query = delete(TaskLog).where(TaskLog.timestamp < cutoff_date)
    result = await db.execute(logs_query)
    logs_deleted = result.rowcount
    
    await db.commit()
    
    return APIResponse(data={
        "logs_deleted": logs_deleted,
        "cutoff_date": cutoff_date.isoformat(),
        "message": f"已清理 {keep_days} 天前的数据"
    })
