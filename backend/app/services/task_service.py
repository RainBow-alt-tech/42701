from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Callable, TypeVar
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
import asyncio
import math

from app.models.task import Task, TaskStep, TaskRun, TaskStatus
from app.models.log import TaskLog, LogLevel
from app.models.alert_rule import AlertRule, AlertHistory, AlertType, AlertSeverity
from app.schemas.task import TaskCreate, TaskUpdate, TaskRunCreate


T = TypeVar('T')


class RetryPolicy:
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
        jitter: bool = True,
        retry_exceptions: tuple = (Exception,)
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.jitter = jitter
        self.retry_exceptions = retry_exceptions
    
    def calculate_delay(self, attempt: int) -> float:
        delay = self.initial_delay * math.pow(self.backoff_factor, attempt)
        
        if self.jitter:
            import random
            delay = delay * (0.5 + random.random())
        
        return min(delay, self.max_delay)


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_task(self, task_data: TaskCreate) -> Task:
        task = Task(
            name=task_data.name,
            description=task_data.description,
            task_type=task_data.task_type,
            is_active=task_data.is_active,
            timeout=task_data.timeout,
            max_retries=task_data.max_retries,
            config=task_data.config
        )
        self.db.add(task)
        await self.db.flush()
        
        if task_data.steps:
            for step_data in task_data.steps:
                step = TaskStep(
                    task_id=task.id,
                    name=step_data.name,
                    step_order=step_data.step_order,
                    step_type=step_data.step_type,
                    config=step_data.config,
                    condition=step_data.condition,
                    error_handling=step_data.error_handling
                )
                self.db.add(step)
        
        await self.db.commit()
        
        query = select(Task).where(Task.id == task.id).options(selectinload(Task.steps))
        result = await self.db.execute(query)
        return result.scalar_one()
    
    async def update_task(self, task_id: int, task_data: TaskUpdate) -> Optional[Task]:
        query = select(Task).where(Task.id == task_id)
        result = await self.db.execute(query)
        task = result.scalar_one_or_none()
        
        if not task:
            return None
        
        update_data = task_data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(task, key, value)
        
        await self.db.commit()
        await self.db.refresh(task)
        
        return task
    
    async def run_task(self, task: Task, run_data: TaskRunCreate) -> TaskRun:
        task_run = TaskRun(
            task_id=task.id,
            task_name=task.name,
            status=TaskStatus.PENDING.value,
            trigger_type=run_data.trigger_type,
            input_params=run_data.input_params,
            retry_count=0
        )
        self.db.add(task_run)
        await self.db.flush()
        
        await self._log_task(
            task_run_id=task_run.id,
            level=LogLevel.INFO,
            message=f"任务 '{task.name}' 已提交执行",
            task_id=task.id
        )
        
        await self.db.commit()
        await self.db.refresh(task_run)
        
        try:
            from app.celery_app import execute_task_celery
            celery_task = execute_task_celery.delay(task_run.id)
            task_run.celery_task_id = celery_task.id
            await self.db.commit()
            await self.db.refresh(task_run)
        except Exception as e:
            await self._log_task(
                task_run_id=task_run.id,
                level=LogLevel.ERROR,
                message=f"提交任务到 Celery 失败: {str(e)}",
                task_id=task.id
            )
        
        return task_run
    
    async def execute_with_retry(
        self,
        func: Callable[..., T],
        retry_policy: RetryPolicy,
        task_run_id: int,
        *args,
        **kwargs
    ) -> T:
        last_exception = None
        
        for attempt in range(retry_policy.max_retries + 1):
            try:
                if attempt > 0:
                    delay = retry_policy.calculate_delay(attempt - 1)
                    await self._log_task(
                        task_run_id=task_run_id,
                        level=LogLevel.WARNING,
                        message=f"第 {attempt} 次重试，等待 {delay:.2f} 秒..."
                    )
                    
                    run_query = select(TaskRun).where(TaskRun.id == task_run_id)
                    run_result = await self.db.execute(run_query)
                    task_run = run_result.scalar_one_or_none()
                    if task_run:
                        task_run.retry_count = attempt
                        await self.db.commit()
                    
                    await asyncio.sleep(delay)
                
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                else:
                    return func(*args, **kwargs)
                    
            except retry_policy.retry_exceptions as e:
                last_exception = e
                if attempt < retry_policy.max_retries:
                    await self._log_task(
                        task_run_id=task_run_id,
                        level=LogLevel.WARNING,
                        message=f"执行失败，准备重试 ({attempt + 1}/{retry_policy.max_retries}): {str(e)}"
                    )
                    continue
                else:
                    await self._log_task(
                        task_run_id=task_run_id,
                        level=LogLevel.ERROR,
                        message=f"重试次数已达上限 ({retry_policy.max_retries})，最终失败: {str(e)}"
                    )
        
        raise last_exception
    
    async def execute_task_sync(self, task_run_id: int) -> Dict[str, Any]:
        query = select(TaskRun).where(TaskRun.id == task_run_id).options(
            selectinload(TaskRun.task).selectinload(Task.steps)
        )
        result = await self.db.execute(query)
        task_run = result.scalar_one_or_none()
        
        if not task_run:
            return {"success": False, "error": "任务执行记录不存在"}
        
        task = task_run.task
        
        task_run.status = TaskStatus.RUNNING.value
        task_run.started_at = datetime.utcnow()
        await self.db.commit()
        
        await self._log_task(
            task_run_id=task_run.id,
            level=LogLevel.INFO,
            message=f"开始执行任务 '{task.name}'",
            task_id=task.id
        )
        
        retry_policy = RetryPolicy(
            max_retries=task.max_retries,
            initial_delay=task.config.get("retry_initial_delay", 1.0) if task.config else 1.0,
            max_delay=task.config.get("retry_max_delay", 60.0) if task.config else 60.0,
            backoff_factor=task.config.get("retry_backoff_factor", 2.0) if task.config else 2.0,
            jitter=task.config.get("retry_jitter", True) if task.config else True
        )
        
        try:
            async def execute_steps():
                return await self._execute_task_steps(task, task_run)
            
            output = await self.execute_with_retry(
                execute_steps,
                retry_policy,
                task_run.id
            )
            
            task_run.status = TaskStatus.SUCCESS.value
            task_run.output = output
            task_run.completed_at = datetime.utcnow()
            
            if task_run.started_at:
                task_run.duration_seconds = int(
                    (task_run.completed_at - task_run.started_at).total_seconds()
                )
            
            await self._log_task(
                task_run_id=task_run.id,
                level=LogLevel.INFO,
                message=f"任务 '{task.name}' 执行成功",
                task_id=task.id
            )
            
            await self.db.commit()
            
            return {"success": True, "output": output, "retry_count": task_run.retry_count}
            
        except Exception as e:
            task_run.status = TaskStatus.FAILED.value
            task_run.error_message = str(e)
            task_run.completed_at = datetime.utcnow()
            
            if task_run.started_at:
                task_run.duration_seconds = int(
                    (task_run.completed_at - task_run.started_at).total_seconds()
                )
            
            await self._log_task(
                task_run_id=task_run.id,
                level=LogLevel.ERROR,
                message=f"任务 '{task.name}' 执行失败: {str(e)}",
                task_id=task.id
            )
            
            await self._check_and_trigger_alert(
                task_run=task_run,
                task=task,
                error_message=str(e)
            )
            
            await self.db.commit()
            
            return {"success": False, "error": str(e), "retry_count": task_run.retry_count}
    
    async def _execute_task_steps(self, task: Task, task_run: TaskRun) -> Dict[str, Any]:
        steps = sorted(task.steps, key=lambda s: s.step_order)
        step_results = {}
        
        for step in steps:
            await self._log_task(
                task_run_id=task_run.id,
                level=LogLevel.INFO,
                message=f"执行步骤: {step.name} (类型: {step.step_type})",
                task_id=task.id,
                step_name=step.name,
                step_order=step.step_order
            )
            
            try:
                result = await self._execute_step(step, task_run, step_results)
                step_results[step.id] = result
                
                await self._log_task(
                    task_run_id=task_run.id,
                    level=LogLevel.INFO,
                    message=f"步骤 '{step.name}' 执行完成",
                    task_id=task.id,
                    step_name=step.name,
                    step_order=step.step_order
                )
                
            except Exception as e:
                await self._log_task(
                    task_run_id=task_run.id,
                    level=LogLevel.ERROR,
                    message=f"步骤 '{step.name}' 执行失败: {str(e)}",
                    task_id=task.id,
                    step_name=step.name,
                    step_order=step.step_order
                )
                
                if step.error_handling == "stop":
                    raise e
                elif step.error_handling == "continue":
                    continue
                elif step.error_handling == "retry":
                    pass
        
        return {"step_results": step_results}
    
    async def _execute_step(self, step: TaskStep, task_run: TaskRun, step_results: Dict) -> Any:
        step_type = step.step_type.lower()
        config = step.config or {}
        
        if step_type == "script":
            return await self._execute_script_step(config, task_run)
        elif step_type == "http_request":
            return await self._execute_http_request_step(config)
        elif step_type == "data_transform":
            return await self._execute_data_transform_step(config, step_results)
        elif step_type == "condition":
            return await self._execute_condition_step(config, step_results)
        elif step_type == "delay":
            return await self._execute_delay_step(config)
        else:
            raise ValueError(f"不支持的步骤类型: {step_type}")
    
    async def _execute_script_step(self, config: Dict, task_run: TaskRun) -> Any:
        from app.services.script_service import ScriptService
        
        script_id = config.get("script_id")
        version = config.get("version")
        if not script_id:
            raise ValueError("脚本步骤需要指定 script_id")
        
        script_service = ScriptService(self.db)
        
        input_params = config.get("input_params", {})
        if task_run.input_params:
            input_params.update(task_run.input_params)
        
        return await script_service.execute_script(script_id, input_params, version=version)
    
    async def _execute_http_request_step(self, config: Dict) -> Any:
        import httpx
        
        method = config.get("method", "GET").upper()
        url = config.get("url")
        headers = config.get("headers", {})
        params = config.get("params", {})
        json_data = config.get("json")
        timeout = config.get("timeout", 30)
        max_retries = config.get("max_retries", 0)
        
        if not url:
            raise ValueError("HTTP 请求步骤需要指定 url")
        
        retry_policy = RetryPolicy(max_retries=max_retries)
        
        async def make_request():
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                if method == "GET":
                    response = await client.get(url, headers=headers, params=params)
                elif method == "POST":
                    response = await client.post(url, headers=headers, params=params, json=json_data)
                elif method == "PUT":
                    response = await client.put(url, headers=headers, params=params, json=json_data)
                elif method == "DELETE":
                    response = await client.delete(url, headers=headers, params=params)
                elif method == "PATCH":
                    response = await client.patch(url, headers=headers, params=params, json=json_data)
                else:
                    raise ValueError(f"不支持的 HTTP 方法: {method}")
                
                response.raise_for_status()
                
                try:
                    result = response.json()
                except:
                    result = {"text": response.text}
                
                return {
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "content": result
                }
        
        return await make_request()
    
    async def _execute_data_transform_step(self, config: Dict, step_results: Dict) -> Any:
        source_step = config.get("source_step")
        transform_rules = config.get("transform_rules", [])
        
        if source_step is None:
            return step_results
        
        source_data = step_results.get(source_step)
        if source_data is None:
            return None
        
        from app.services.data_processor import DataProcessor
        processor = DataProcessor()
        
        result = processor.transform_data(source_data, transform_rules)
        return result
    
    async def _execute_condition_step(self, config: Dict, step_results: Dict) -> Any:
        condition = config.get("condition", "true")
        variables = {**step_results}
        
        try:
            result = eval(condition, {"__builtins__": {}}, variables)
            return {"condition_result": bool(result)}
        except Exception as e:
            return {"condition_result": False, "error": str(e)}
    
    async def _execute_delay_step(self, config: Dict) -> Any:
        delay_seconds = config.get("seconds", 1)
        await asyncio.sleep(delay_seconds)
        return {"delayed_seconds": delay_seconds}
    
    async def _check_and_trigger_alert(
        self,
        task_run: TaskRun,
        task: Task,
        error_message: str
    ) -> None:
        query = select(AlertRule).where(
            AlertRule.is_enabled == True,
            (AlertRule.task_id == task.id) |
            (AlertRule.task_name_pattern == None)
        )
        result = await self.db.execute(query)
        alert_rules = result.scalars().all()
        
        for rule in alert_rules:
            if rule.task_name_pattern:
                import re
                if not re.match(rule.task_name_pattern, task.name):
                    continue
            
            if rule.last_triggered_at:
                cooldown_minutes = rule.cooldown_minutes
                cutoff_time = datetime.utcnow() - timedelta(minutes=cooldown_minutes)
                if rule.last_triggered_at > cutoff_time:
                    continue
            
            alert_type = rule.alert_type
            should_trigger = False
            
            if alert_type == AlertType.TASK_FAILED.value:
                should_trigger = True
            elif alert_type == AlertType.HIGH_ERROR_RATE.value:
                should_trigger = await self._check_error_rate(rule, task.id)
            elif alert_type == AlertType.LOW_SUCCESS_RATE.value:
                should_trigger = await self._check_success_rate(rule, task.id)
            elif alert_type == AlertType.TASK_TIMEOUT.value:
                duration = task_run.duration_seconds or 0
                timeout_threshold = rule.thresholds.get("timeout_seconds", 300)
                should_trigger = duration >= timeout_threshold
            
            if should_trigger:
                await self._create_alert_history(
                    rule=rule,
                    task_run=task_run,
                    task=task,
                    error_message=error_message
                )
                
                rule.last_triggered_at = datetime.utcnow()
                await self.db.commit()
    
    async def _check_error_rate(self, rule: AlertRule, task_id: int) -> bool:
        window_minutes = rule.aggregation_window_minutes
        threshold = rule.thresholds.get("error_rate", 0.5)
        min_count = rule.thresholds.get("min_count", 5)
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        total_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.task_id == task_id,
            TaskRun.created_at >= cutoff_time
        )
        total_result = await self.db.execute(total_query)
        total_count = total_result.scalar_one()
        
        if total_count < min_count:
            return False
        
        failed_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.task_id == task_id,
            TaskRun.created_at >= cutoff_time,
            TaskRun.status == TaskStatus.FAILED.value
        )
        failed_result = await self.db.execute(failed_query)
        failed_count = failed_result.scalar_one()
        
        error_rate = failed_count / total_count if total_count > 0 else 0
        return error_rate >= threshold
    
    async def _check_success_rate(self, rule: AlertRule, task_id: int) -> bool:
        window_minutes = rule.aggregation_window_minutes
        threshold = rule.thresholds.get("success_rate", 0.8)
        min_count = rule.thresholds.get("min_count", 5)
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        total_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.task_id == task_id,
            TaskRun.created_at >= cutoff_time
        )
        total_result = await self.db.execute(total_query)
        total_count = total_result.scalar_one()
        
        if total_count < min_count:
            return False
        
        success_query = select(func.count()).select_from(TaskRun).where(
            TaskRun.task_id == task_id,
            TaskRun.created_at >= cutoff_time,
            TaskRun.status == TaskStatus.SUCCESS.value
        )
        success_result = await self.db.execute(success_query)
        success_count = success_result.scalar_one()
        
        success_rate = success_count / total_count if total_count > 0 else 0
        return success_rate <= threshold
    
    async def _create_alert_history(
        self,
        rule: AlertRule,
        task_run: TaskRun,
        task: Task,
        error_message: str
    ) -> AlertHistory:
        alert = AlertHistory(
            alert_rule_id=rule.id,
            alert_type=rule.alert_type,
            severity=rule.severity,
            task_id=task.id,
            task_run_id=task_run.id,
            task_name=task.name,
            message=f"任务 '{task.name}' 执行失败: {error_message[:500]}",
            details={
                "task_run_id": task_run.id,
                "error_message": error_message,
                "rule_name": rule.name,
                "severity": rule.severity
            },
            notification_status="pending"
        )
        self.db.add(alert)
        await self.db.flush()
        
        if rule.notification_types:
            from app.services.notification_service import NotificationService
            
            notif_service = NotificationService(self.db)
            
            for notif_type in rule.notification_types:
                recipients = rule.recipients
                if not recipients:
                    continue
                
                for recipient in recipients:
                    message = f"[PyFlow 告警 - {rule.severity.upper()}]\n"
                    message += f"规则: {rule.name}\n"
                    message += f"任务: {task.name}\n"
                    message += f"错误: {error_message[:200]}\n"
                    message += f"时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
                    
                    await notif_service.send_notification(
                        notification_type=notif_type,
                        recipient=recipient,
                        subject=f"[PyFlow 告警] 任务 {task.name} 执行失败",
                        content=message
                    )
        
        await self.db.commit()
        return alert
    
    async def _log_task(
        self,
        task_run_id: int,
        level: LogLevel,
        message: str,
        task_id: Optional[int] = None,
        step_name: Optional[str] = None,
        step_order: Optional[int] = None,
        details: Optional[str] = None
    ) -> TaskLog:
        log = TaskLog(
            task_id=task_id,
            task_run_id=task_run_id,
            step_name=step_name,
            step_order=step_order,
            level=level.value,
            message=message,
            details=details
        )
        self.db.add(log)
        return log
