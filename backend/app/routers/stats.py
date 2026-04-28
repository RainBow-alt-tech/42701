from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.database import get_db
from app.models.task import Task, TaskRun, TaskStatus
from app.models.log import TaskLog, LogLevel
from app.models.alert_rule import AlertHistory, AlertSeverity
from app.schemas.common import APIResponse

router = APIRouter()


@router.get("/dashboard", response_model=APIResponse[dict])
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db)
):
    total_tasks_query = select(func.count()).select_from(Task)
    total_tasks_result = await db.execute(total_tasks_query)
    total_tasks = total_tasks_result.scalar_one()
    
    active_tasks_query = select(func.count()).select_from(Task).where(Task.is_active == True)
    active_tasks_result = await db.execute(active_tasks_query)
    active_tasks = active_tasks_result.scalar_one()
    
    total_runs_query = select(func.count()).select_from(TaskRun)
    total_runs_result = await db.execute(total_runs_query)
    total_runs = total_runs_result.scalar_one()
    
    success_runs_query = select(func.count()).select_from(TaskRun).where(
        TaskRun.status == TaskStatus.SUCCESS.value
    )
    success_runs_result = await db.execute(success_runs_query)
    success_runs = success_runs_result.scalar_one()
    
    failed_runs_query = select(func.count()).select_from(TaskRun).where(
        TaskRun.status == TaskStatus.FAILED.value
    )
    failed_runs_result = await db.execute(failed_runs_query)
    failed_runs = failed_runs_result.scalar_one()
    
    running_runs_query = select(func.count()).select_from(TaskRun).where(
        TaskRun.status == TaskStatus.RUNNING.value
    )
    running_runs_result = await db.execute(running_runs_query)
    running_runs = running_runs_result.scalar_one()
    
    success_rate = 0
    if total_runs > 0:
        success_rate = round((success_runs / total_runs) * 100, 2)
    
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    today_runs_query = select(func.count()).select_from(TaskRun).where(
        TaskRun.created_at >= today_start
    )
    today_runs_result = await db.execute(today_runs_query)
    today_runs = today_runs_result.scalar_one()
    
    today_success_query = select(func.count()).select_from(TaskRun).where(
        TaskRun.created_at >= today_start,
        TaskRun.status == TaskStatus.SUCCESS.value
    )
    today_success_result = await db.execute(today_success_query)
    today_success = today_success_result.scalar_one()
    
    today_failed_query = select(func.count()).select_from(TaskRun).where(
        TaskRun.created_at >= today_start,
        TaskRun.status == TaskStatus.FAILED.value
    )
    today_failed_result = await db.execute(today_failed_query)
    today_failed = today_failed_result.scalar_one()
    
    unacknowledged_alerts_query = select(func.count()).select_from(AlertHistory).where(
        AlertHistory.is_acknowledged == False
    )
    unacknowledged_alerts_result = await db.execute(unacknowledged_alerts_query)
    unacknowledged_alerts = unacknowledged_alerts_result.scalar_one()
    
    critical_alerts_query = select(func.count()).select_from(AlertHistory).where(
        AlertHistory.severity == AlertSeverity.CRITICAL.value,
        AlertHistory.is_acknowledged == False
    )
    critical_alerts_result = await db.execute(critical_alerts_query)
    critical_alerts = critical_alerts_result.scalar_one()
    
    return APIResponse(data={
        "tasks": {
            "total": total_tasks,
            "active": active_tasks,
            "total_runs": total_runs,
            "success_runs": success_runs,
            "failed_runs": failed_runs,
            "running_runs": running_runs,
            "success_rate": success_rate,
            "today_runs": today_runs,
            "today_success": today_success,
            "today_failed": today_failed
        },
        "alerts": {
            "unacknowledged": unacknowledged_alerts,
            "critical": critical_alerts
        }
    })


@router.get("/task-runs-trend", response_model=APIResponse[list])
async def get_task_runs_trend(
    days: int = Query(default=7, ge=1, le=30),
    db: AsyncSession = Depends(get_db)
):
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    result = []
    
    for i in range(days):
        current_date = start_date + timedelta(days=i)
        date_start = datetime.combine(current_date.date(), datetime.min.time())
        date_end = datetime.combine(current_date.date(), datetime.max.time())
        
        total_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.created_at >= date_start,
            TaskRun.created_at < date_end
        )
        total_result = await db.execute(total_query)
        total = total_result.scalar_one()
        
        success_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.created_at >= date_start,
            TaskRun.created_at < date_end,
            TaskRun.status == TaskStatus.SUCCESS.value
        )
        success_result = await db.execute(success_query)
        success = success_result.scalar_one()
        
        failed_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.created_at >= date_start,
            TaskRun.created_at < date_end,
            TaskRun.status == TaskStatus.FAILED.value
        )
        failed_result = await db.execute(failed_query)
        failed = failed_result.scalar_one()
        
        success_rate = 0
        if total > 0:
            success_rate = round((success / total) * 100, 2)
        
        result.append({
            "date": current_date.strftime("%Y-%m-%d"),
            "total": total,
            "success": success,
            "failed": failed,
            "success_rate": success_rate
        })
    
    return APIResponse(data=result)


@router.get("/task-status-distribution", response_model=APIResponse[dict])
async def get_task_status_distribution(
    db: AsyncSession = Depends(get_db)
):
    statuses = [
        TaskStatus.PENDING.value,
        TaskStatus.RUNNING.value,
        TaskStatus.SUCCESS.value,
        TaskStatus.FAILED.value,
        TaskStatus.CANCELLED.value,
        TaskStatus.TIMEOUT.value
    ]
    
    distribution = {}
    
    for status in statuses:
        query = select(func.count()).select_from(TaskRun).where(TaskRun.status == status)
        result = await db.execute(query)
        distribution[status] = result.scalar_one()
    
    return APIResponse(data=distribution)


@router.get("/log-level-distribution", response_model=APIResponse[dict])
async def get_log_level_distribution(
    hours: int = Query(default=24, ge=1, le=168),
    db: AsyncSession = Depends(get_db)
):
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    
    levels = [
        LogLevel.DEBUG.value,
        LogLevel.INFO.value,
        LogLevel.WARNING.value,
        LogLevel.ERROR.value,
        LogLevel.CRITICAL.value
    ]
    
    distribution = {}
    
    for level in levels:
        query = select(func.count()).select_from(TaskLog).where(
            TaskLog.level == level,
            TaskLog.timestamp >= cutoff_time
        )
        result = await db.execute(query)
        distribution[level] = result.scalar_one()
    
    return APIResponse(data=distribution)


@router.get("/alert-severity-distribution", response_model=APIResponse[dict])
async def get_alert_severity_distribution(
    db: AsyncSession = Depends(get_db)
):
    severities = [
        AlertSeverity.LOW.value,
        AlertSeverity.MEDIUM.value,
        AlertSeverity.HIGH.value,
        AlertSeverity.CRITICAL.value
    ]
    
    distribution = {}
    
    for severity in severities:
        query = select(func.count()).select_from(AlertHistory).where(
            AlertHistory.severity == severity,
            AlertHistory.is_acknowledged == False
        )
        result = await db.execute(query)
        distribution[severity] = result.scalar_one()
    
    return APIResponse(data=distribution)


@router.get("/recent-failed-tasks", response_model=APIResponse[list])
async def get_recent_failed_tasks(
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db)
):
    query = select(TaskRun).where(
        TaskRun.status == TaskStatus.FAILED.value
    ).order_by(TaskRun.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    failed_runs = result.scalars().all()
    
    result_list = []
    for run in failed_runs:
        result_list.append({
            "id": run.id,
            "task_id": run.task_id,
            "task_name": run.task_name,
            "error_message": run.error_message,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "duration_seconds": run.duration_seconds
        })
    
    return APIResponse(data=result_list)


@router.get("/top-tasks", response_model=APIResponse[list])
async def get_top_tasks(
    limit: int = Query(default=10, ge=1, le=20),
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy.orm import joinedload
    
    query = select(Task).options(joinedload(Task.runs)).order_by(Task.usage_count.desc()).limit(limit)
    result = await db.execute(query)
    tasks = result.unique().scalars().all()
    
    result_list = []
    for task in tasks:
        total_runs = len(task.runs)
        success_runs = sum(1 for r in task.runs if r.status == TaskStatus.SUCCESS.value)
        
        success_rate = 0
        if total_runs > 0:
            success_rate = round((success_runs / total_runs) * 100, 2)
        
        result_list.append({
            "id": task.id,
            "name": task.name,
            "description": task.description,
            "usage_count": task.usage_count,
            "total_runs": total_runs,
            "success_runs": success_runs,
            "success_rate": success_rate,
            "is_active": task.is_active
        })
    
    return APIResponse(data=result_list)


@router.get("/hourly-distribution", response_model=APIResponse[list])
async def get_hourly_distribution(
    hours: int = Query(default=24, ge=1, le=168),
    db: AsyncSession = Depends(get_db)
):
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    result = []
    
    for i in range(hours):
        current_hour = end_time - timedelta(hours=i)
        hour_start = current_hour.replace(minute=0, second=0, microsecond=0)
        hour_end = hour_start + timedelta(hours=1)
        
        total_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.created_at >= hour_start,
            TaskRun.created_at < hour_end
        )
        total_result = await db.execute(total_query)
        total = total_result.scalar_one()
        
        success_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.created_at >= hour_start,
            TaskRun.created_at < hour_end,
            TaskRun.status == TaskStatus.SUCCESS.value
        )
        success_result = await db.execute(success_query)
        success = success_result.scalar_one()
        
        result.append({
            "hour": hour_start.strftime("%Y-%m-%d %H:00"),
            "total": total,
            "success": success,
            "failed": total - success
        })
    
    return APIResponse(data=list(reversed(result)))
