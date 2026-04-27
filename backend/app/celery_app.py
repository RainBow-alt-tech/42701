from celery import Celery
from celery.schedules import crontab
from datetime import datetime

from app.config import settings


celery_app = Celery(
    "pyflow_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,
    task_soft_time_limit=3300,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    broker_connection_retry_on_startup=True,
)


celery_app.conf.beat_schedule = {
    "check-scheduled-tasks": {
        "task": "app.celery_app.check_scheduled_tasks",
        "schedule": crontab(minute="*"),
    },
    "clean-old-notifications": {
        "task": "app.celery_app.clean_old_notifications",
        "schedule": crontab(hour=2, minute=0),
    },
    "send-pending-notifications": {
        "task": "app.celery_app.send_pending_notifications",
        "schedule": crontab(minute="*/5"),
    },
}


@celery_app.task(bind=True, name="app.celery_app.execute_task_celery")
def execute_task_celery(self, task_run_id: int):
    import asyncio
    
    async def run_task():
        from app.database import async_session_maker
        from app.services.task_service import TaskService
        from app.models.task import TaskRun, TaskStatus
        from app.models.notification import Notification, NotificationType
        from app.services.notification_service import NotificationService
        
        async with async_session_maker() as session:
            try:
                task_service = TaskService(session)
                result = await task_service.execute_task_sync(task_run_id)
                
                if not result.get("success"):
                    query = select(TaskRun).where(TaskRun.id == task_run_id)
                    result_q = await session.execute(query)
                    task_run = result_q.scalar_one_or_none()
                    
                    if task_run:
                        notif_service = NotificationService(session)
                        await notif_service.create_task_failed_notification(
                            task_run_id=task_run_id,
                            task_name=task_run.task_name,
                            error_message=result.get("error", "未知错误")
                        )
                
                return result
                
            except Exception as e:
                return {"success": False, "error": str(e)}
    
    from sqlalchemy import select
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(run_task())
    return result


@celery_app.task(bind=True, name="app.celery_app.execute_workflow_celery")
def execute_workflow_celery(self, workflow_run_id: int):
    import asyncio
    
    async def run_workflow():
        from app.database import async_session_maker
        from app.services.workflow_service import WorkflowService
        
        async with async_session_maker() as session:
            try:
                workflow_service = WorkflowService(session)
                result = await workflow_service.execute_workflow(workflow_run_id)
                return result
            except Exception as e:
                return {"success": False, "error": str(e)}
    
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(run_workflow())
    return result


@celery_app.task(bind=True, name="app.celery_app.check_scheduled_tasks")
def check_scheduled_tasks(self):
    import asyncio
    from datetime import datetime, timedelta
    from croniter import croniter
    
    async def check():
        from app.database import async_session_maker
        from app.models.schedule import Schedule, ScheduleType
        from app.models.task import Task
        from sqlalchemy import select
        
        async with async_session_maker() as session:
            query = select(Schedule).where(
                Schedule.is_active == True
            )
            result = await session.execute(query)
            schedules = result.scalars().all()
            
            now = datetime.utcnow()
            
            for schedule in schedules:
                should_run = False
                
                if schedule.schedule_type == ScheduleType.CRON.value:
                    if schedule.cron_expression:
                        try:
                            cron = croniter(schedule.cron_expression, schedule.last_run_at or now - timedelta(hours=1))
                            next_run = cron.get_next(datetime)
                            
                            if next_run <= now and (
                                not schedule.last_run_at or 
                                (now - schedule.last_run_at).total_seconds() > 60
                            ):
                                should_run = True
                        except Exception:
                            pass
                
                elif schedule.schedule_type == ScheduleType.INTERVAL.value:
                    if schedule.interval_seconds:
                        if not schedule.last_run_at:
                            should_run = True
                        else:
                            elapsed = (now - schedule.last_run_at).total_seconds()
                            if elapsed >= schedule.interval_seconds:
                                should_run = True
                
                elif schedule.schedule_type == ScheduleType.ONCE.value:
                    if schedule.specific_time:
                        if schedule.specific_time <= now and not schedule.last_run_at:
                            should_run = True
                
                if schedule.start_date and now < schedule.start_date:
                    should_run = False
                
                if schedule.end_date and now > schedule.end_date:
                    should_run = False
                    schedule.is_active = False
                
                if schedule.max_runs and schedule.current_run_count >= schedule.max_runs:
                    should_run = False
                    schedule.is_active = False
                
                if should_run:
                    task_query = select(Task).where(Task.id == schedule.task_id)
                    task_result = await session.execute(task_query)
                    task = task_result.scalar_one_or_none()
                    
                    if task and task.is_active:
                        from app.services.task_service import TaskService
                        from app.schemas.task import TaskRunCreate
                        
                        task_service = TaskService(session)
                        
                        run_data = TaskRunCreate(
                            input_params=schedule.input_params,
                            trigger_type="scheduled"
                        )
                        
                        task_run = await task_service.run_task(task, run_data)
                        
                        schedule.last_run_at = now
                        schedule.current_run_count += 1
                        
                        try:
                            if schedule.schedule_type == ScheduleType.CRON.value and schedule.cron_expression:
                                cron = croniter(schedule.cron_expression, now)
                                schedule.next_run_at = cron.get_next(datetime)
                        except Exception:
                            pass
                        
                        await session.commit()
            
            return {"checked": len(schedules)}
    
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(check())
    return result


@celery_app.task(bind=True, name="app.celery_app.clean_old_notifications")
def clean_old_notifications(self):
    import asyncio
    from datetime import datetime, timedelta
    
    async def clean():
        from app.database import async_session_maker
        from app.models.notification import Notification, NotificationStatus
        from sqlalchemy import delete, select, func
        
        async with async_session_maker() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            count_query = select(func.count()).where(
                Notification.created_at < cutoff_date,
                Notification.status == NotificationStatus.SENT.value
            )
            count_result = await session.execute(count_query)
            delete_count = count_result.scalar_one()
            
            delete_stmt = delete(Notification).where(
                Notification.created_at < cutoff_date,
                Notification.status == NotificationStatus.SENT.value
            )
            await session.execute(delete_stmt)
            await session.commit()
            
            return {"deleted": delete_count}
    
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(clean())
    return result


@celery_app.task(bind=True, name="app.celery_app.send_pending_notifications")
def send_pending_notifications(self):
    import asyncio
    
    async def send():
        from app.database import async_session_maker
        from app.services.notification_service import NotificationService
        
        async with async_session_maker() as session:
            notif_service = NotificationService(session)
            count = await notif_service.send_pending_notifications()
            return {"sent": count}
    
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(send())
    return result


@celery_app.task(bind=True, name="app.celery_app.execute_script_task")
def execute_script_task(self, script_id: int, input_params: dict = None):
    import asyncio
    
    async def run():
        from app.database import async_session_maker
        from app.services.script_service import ScriptService
        
        async with async_session_maker() as session:
            script_service = ScriptService(session)
            result = await script_service.execute_script(
                script_id,
                input_params or {}
            )
            return result
    
    loop = asyncio.get_event_loop()
    result = loop.run_until_complete(run())
    return result
