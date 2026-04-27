from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.workflow import Workflow, WorkflowStep, WorkflowRun
from app.models.task import Task, TaskRun
from app.models.log import TaskLog, LogLevel


class WorkflowService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def execute_workflow(self, workflow_run_id: int) -> Dict[str, Any]:
        query = select(WorkflowRun).where(WorkflowRun.id == workflow_run_id).options(
            selectinload(WorkflowRun.workflow).selectinload(Workflow.steps)
        )
        result = await self.db.execute(query)
        workflow_run = result.scalar_one_or_none()
        
        if not workflow_run:
            return {"success": False, "error": "工作流执行记录不存在"}
        
        workflow = workflow_run.workflow
        
        workflow_run.status = "running"
        workflow_run.started_at = datetime.utcnow()
        await self.db.commit()
        
        await self._log_workflow(
            workflow_run_id=workflow_run.id,
            level=LogLevel.INFO,
            message=f"开始执行工作流 '{workflow.name}'"
        )
        
        try:
            step_results = await self._execute_workflow_steps(workflow, workflow_run)
            
            workflow_run.status = "success"
            workflow_run.step_results = step_results
            workflow_run.completed_at = datetime.utcnow()
            
            if workflow_run.started_at:
                workflow_run.duration_seconds = int(
                    (workflow_run.completed_at - workflow_run.started_at).total_seconds()
                )
            
            await self._log_workflow(
                workflow_run_id=workflow_run.id,
                level=LogLevel.INFO,
                message=f"工作流 '{workflow.name}' 执行成功"
            )
            
            await self.db.commit()
            
            return {"success": True, "step_results": step_results}
            
        except Exception as e:
            workflow_run.status = "failed"
            workflow_run.error_message = str(e)
            workflow_run.completed_at = datetime.utcnow()
            
            if workflow_run.started_at:
                workflow_run.duration_seconds = int(
                    (workflow_run.completed_at - workflow_run.started_at).total_seconds()
                )
            
            await self._log_workflow(
                workflow_run_id=workflow_run.id,
                level=LogLevel.ERROR,
                message=f"工作流 '{workflow.name}' 执行失败: {str(e)}"
            )
            
            await self.db.commit()
            
            return {"success": False, "error": str(e)}
    
    async def _execute_workflow_steps(
        self,
        workflow: Workflow,
        workflow_run: WorkflowRun
    ) -> Dict[str, Any]:
        steps = sorted(workflow.steps, key=lambda s: s.step_order)
        step_results = {}
        variables = {}
        
        if workflow_run.variables:
            variables.update(workflow_run.variables)
        if workflow_run.input_params:
            variables.update(workflow_run.input_params)
        
        for step in steps:
            await self._log_workflow(
                workflow_run_id=workflow_run.id,
                level=LogLevel.INFO,
                message=f"执行工作流步骤: {step.name} (类型: {step.step_type})"
            )
            
            try:
                should_execute = await self._check_step_condition(step, variables)
                
                if not should_execute:
                    await self._log_workflow(
                        workflow_run_id=workflow_run.id,
                        level=LogLevel.INFO,
                        message=f"步骤 '{step.name}' 条件不满足，跳过执行"
                    )
                    step_results[step.id] = {"skipped": True, "reason": "condition_not_met"}
                    continue
                
                result = await self._execute_workflow_step(step, variables, step_results)
                step_results[step.id] = result
                
                if step.output_mapping:
                    for var_name, result_key in step.output_mapping.items():
                        if isinstance(result, dict) and result_key in result:
                            variables[var_name] = result[result_key]
                
                await self._log_workflow(
                    workflow_run_id=workflow_run.id,
                    level=LogLevel.INFO,
                    message=f"工作流步骤 '{step.name}' 执行完成"
                )
                
            except Exception as e:
                await self._log_workflow(
                    workflow_run_id=workflow_run.id,
                    level=LogLevel.ERROR,
                    message=f"工作流步骤 '{step.name}' 执行失败: {str(e)}"
                )
                
                if step.error_handling == "stop":
                    raise e
        
        workflow_run.variables = variables
        return step_results
    
    async def _check_step_condition(
        self,
        step: WorkflowStep,
        variables: Dict[str, Any]
    ) -> bool:
        if not step.condition:
            return True
        
        try:
            result = eval(step.condition, {"__builtins__": {}}, variables)
            return bool(result)
        except Exception as e:
            return False
    
    async def _execute_workflow_step(
        self,
        step: WorkflowStep,
        variables: Dict[str, Any],
        step_results: Dict[str, Any]
    ) -> Any:
        step_type = step.step_type.lower()
        
        if step_type == "task":
            return await self._execute_task_step(step, variables)
        elif step_type == "workflow":
            return await self._execute_subworkflow_step(step, variables)
        elif step_type == "condition":
            return await self._execute_condition_step(step, variables)
        elif step_type == "delay":
            return await self._execute_delay_step(step)
        elif step_type == "parallel":
            return await self._execute_parallel_step(step, variables, step_results)
        elif step_type == "loop":
            return await self._execute_loop_step(step, variables, step_results)
        else:
            raise ValueError(f"不支持的工作流步骤类型: {step_type}")
    
    async def _execute_task_step(self, step: WorkflowStep, variables: Dict[str, Any]) -> Any:
        from app.services.task_service import TaskService
        
        task_id = step.target_task_id
        if not task_id:
            raise ValueError("任务步骤需要指定 target_task_id")
        
        task_query = select(Task).where(Task.id == task_id)
        task_result = await self.db.execute(task_query)
        task = task_result.scalar_one_or_none()
        
        if not task:
            raise ValueError(f"任务 {task_id} 不存在")
        
        input_params = {}
        if step.input_mapping:
            for var_name, param_name in step.input_mapping.items():
                if var_name in variables:
                    input_params[param_name] = variables[var_name]
        
        task_service = TaskService(self.db)
        
        from app.schemas.task import TaskRunCreate
        run_data = TaskRunCreate(input_params=input_params, trigger_type="workflow")
        
        task_run = await task_service.run_task(task, run_data)
        
        result = await task_service.execute_task_sync(task_run.id)
        
        return result
    
    async def _execute_subworkflow_step(self, step: WorkflowStep, variables: Dict[str, Any]) -> Any:
        workflow_id = step.target_workflow_id
        if not workflow_id:
            raise ValueError("子工作流步骤需要指定 target_workflow_id")
        
        workflow_query = select(Workflow).where(Workflow.id == workflow_id)
        workflow_result = await self.db.execute(workflow_query)
        workflow = workflow_result.scalar_one_or_none()
        
        if not workflow:
            raise ValueError(f"工作流 {workflow_id} 不存在")
        
        input_params = {}
        if step.input_mapping:
            for var_name, param_name in step.input_mapping.items():
                if var_name in variables:
                    input_params[param_name] = variables[var_name]
        
        workflow_run = WorkflowRun(
            workflow_id=workflow.id,
            workflow_name=workflow.name,
            status="pending",
            trigger_type="subworkflow",
            input_params=input_params,
            variables={**(workflow.variables or {}), **variables}
        )
        self.db.add(workflow_run)
        await self.db.commit()
        await self.db.refresh(workflow_run)
        
        result = await self.execute_workflow(workflow_run.id)
        
        return result
    
    async def _execute_condition_step(self, step: WorkflowStep, variables: Dict[str, Any]) -> Any:
        condition = step.condition or "true"
        
        try:
            result = eval(condition, {"__builtins__": {}}, variables)
            return {"condition_result": bool(result)}
        except Exception as e:
            return {"condition_result": False, "error": str(e)}
    
    async def _execute_delay_step(self, step: WorkflowStep) -> Any:
        import asyncio
        
        delay_seconds = step.config.get("seconds", 1) if step.config else 1
        await asyncio.sleep(delay_seconds)
        return {"delayed_seconds": delay_seconds}
    
    async def _execute_parallel_step(
        self,
        step: WorkflowStep,
        variables: Dict[str, Any],
        step_results: Dict[str, Any]
    ) -> Any:
        import asyncio
        
        config = step.config or {}
        parallel_tasks = config.get("tasks", [])
        
        async def execute_parallel_task(task_config: Dict):
            task_id = task_config.get("task_id")
            if not task_id:
                return {"error": "task_id not specified"}
            
            from app.services.task_service import TaskService
            
            task_query = select(Task).where(Task.id == task_id)
            task_result = await self.db.execute(task_query)
            task = task_result.scalar_one_or_none()
            
            if not task:
                return {"error": f"task {task_id} not found"}
            
            task_service = TaskService(self.db)
            from app.schemas.task import TaskRunCreate
            run_data = TaskRunCreate(input_params=variables, trigger_type="parallel")
            
            task_run = await task_service.run_task(task, run_data)
            return await task_service.execute_task_sync(task_run.id)
        
        tasks = [execute_parallel_task(task_config) for task_config in parallel_tasks]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({"index": i, "error": str(result)})
            else:
                processed_results.append(result)
        
        return {"results": processed_results}
    
    async def _execute_loop_step(
        self,
        step: WorkflowStep,
        variables: Dict[str, Any],
        step_results: Dict[str, Any]
    ) -> Any:
        loop_config = step.loop_config or {}
        loop_type = loop_config.get("type", "count")
        results = []
        
        if loop_type == "count":
            count = loop_config.get("count", 1)
            for i in range(count):
                variables["loop_index"] = i
                variables["loop_count"] = count
                result = await self._execute_loop_iteration(step, variables)
                results.append(result)
        
        elif loop_type == "list":
            list_var = loop_config.get("list_variable")
            if list_var and list_var in variables:
                items = variables[list_var]
                for i, item in enumerate(items):
                    variables["loop_index"] = i
                    variables["loop_item"] = item
                    result = await self._execute_loop_iteration(step, variables)
                    results.append(result)
        
        elif loop_type == "condition":
            condition = loop_config.get("condition", "False")
            max_iterations = loop_config.get("max_iterations", 100)
            iteration = 0
            
            while iteration < max_iterations:
                try:
                    should_continue = eval(condition, {"__builtins__": {}}, variables)
                    if not bool(should_continue):
                        break
                except:
                    break
                
                variables["loop_index"] = iteration
                result = await self._execute_loop_iteration(step, variables)
                results.append(result)
                iteration += 1
        
        return {"iterations": len(results), "results": results}
    
    async def _execute_loop_iteration(self, step: WorkflowStep, variables: Dict[str, Any]) -> Any:
        if step.target_task_id:
            from app.services.task_service import TaskService
            
            task_query = select(Task).where(Task.id == step.target_task_id)
            task_result = await self.db.execute(task_query)
            task = task_result.scalar_one_or_none()
            
            if task:
                task_service = TaskService(self.db)
                from app.schemas.task import TaskRunCreate
                run_data = TaskRunCreate(input_params=variables, trigger_type="loop")
                
                task_run = await task_service.run_task(task, run_data)
                return await task_service.execute_task_sync(task_run.id)
        
        return None
    
    async def _log_workflow(
        self,
        workflow_run_id: int,
        level: LogLevel,
        message: str,
        details: Optional[str] = None
    ) -> TaskLog:
        log = TaskLog(
            workflow_run_id=workflow_run_id,
            level=level.value,
            message=message,
            details=details
        )
        self.db.add(log)
        return log
