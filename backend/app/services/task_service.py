from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.task import Task, TaskStep, TaskRun, TaskStatus
from app.models.log import TaskLog, LogLevel
from app.schemas.task import TaskCreate, TaskUpdate, TaskRunCreate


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
        
        try:
            output = await self._execute_task_steps(task, task_run)
            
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
            
            return {"success": True, "output": output}
            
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
            
            await self.db.commit()
            
            return {"success": False, "error": str(e)}
    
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
        if not script_id:
            raise ValueError("脚本步骤需要指定 script_id")
        
        script_service = ScriptService(self.db)
        
        input_params = config.get("input_params", {})
        if task_run.input_params:
            input_params.update(task_run.input_params)
        
        return await script_service.execute_script(script_id, input_params)
    
    async def _execute_http_request_step(self, config: Dict) -> Any:
        import httpx
        
        method = config.get("method", "GET").upper()
        url = config.get("url")
        headers = config.get("headers", {})
        params = config.get("params", {})
        json_data = config.get("json")
        timeout = config.get("timeout", 30)
        
        if not url:
            raise ValueError("HTTP 请求步骤需要指定 url")
        
        async with httpx.AsyncClient(timeout=timeout) as client:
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
            
            try:
                result = response.json()
            except:
                result = {"text": response.text}
            
            return {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "content": result
            }
    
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
        import asyncio
        
        delay_seconds = config.get("seconds", 1)
        await asyncio.sleep(delay_seconds)
        return {"delayed_seconds": delay_seconds}
    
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
