from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.workflow import Workflow, WorkflowStep, WorkflowRun
from app.schemas.workflow import (
    WorkflowCreate, WorkflowUpdate, WorkflowResponse, WorkflowListResponse,
    WorkflowStepCreate, WorkflowStepResponse,
    WorkflowRunCreate, WorkflowRunResponse
)
from app.schemas.common import APIResponse

router = APIRouter()


@router.post("", response_model=APIResponse[WorkflowResponse])
async def create_workflow(
    workflow_data: WorkflowCreate,
    db: AsyncSession = Depends(get_db)
):
    workflow = Workflow(
        name=workflow_data.name,
        description=workflow_data.description,
        is_active=workflow_data.is_active,
        timeout=workflow_data.timeout,
        max_retries=workflow_data.max_retries,
        variables=workflow_data.variables
    )
    db.add(workflow)
    await db.flush()
    
    if workflow_data.steps:
        for step_data in workflow_data.steps:
            step = WorkflowStep(
                workflow_id=workflow.id,
                name=step_data.name,
                step_order=step_data.step_order,
                step_type=step_data.step_type,
                target_task_id=step_data.target_task_id,
                target_workflow_id=step_data.target_workflow_id,
                config=step_data.config,
                input_mapping=step_data.input_mapping,
                output_mapping=step_data.output_mapping,
                condition=step_data.condition,
                loop_config=step_data.loop_config,
                error_handling=step_data.error_handling,
                timeout=step_data.timeout
            )
            db.add(step)
    
    await db.commit()
    
    query = select(Workflow).where(Workflow.id == workflow.id).options(selectinload(Workflow.steps))
    result = await db.execute(query)
    workflow = result.scalar_one()
    
    return APIResponse(data=WorkflowResponse.model_validate(workflow))


@router.get("", response_model=APIResponse[WorkflowListResponse])
async def list_workflows(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    is_active: Optional[bool] = None,
    keyword: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).options(selectinload(Workflow.steps))
    
    if is_active is not None:
        query = query.where(Workflow.is_active == is_active)
    if keyword:
        query = query.where(
            (Workflow.name.contains(keyword)) |
            (Workflow.description.contains(keyword))
        )
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(Workflow.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    workflows = result.scalars().all()
    
    return APIResponse(data=WorkflowListResponse(
        items=[WorkflowResponse.model_validate(w) for w in workflows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{workflow_id}", response_model=APIResponse[WorkflowResponse])
async def get_workflow(
    workflow_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.id == workflow_id).options(selectinload(Workflow.steps))
    result = await db.execute(query)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    return APIResponse(data=WorkflowResponse.model_validate(workflow))


@router.put("/{workflow_id}", response_model=APIResponse[WorkflowResponse])
async def update_workflow(
    workflow_id: int,
    workflow_data: WorkflowUpdate,
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.id == workflow_id)
    result = await db.execute(query)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    update_data = workflow_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(workflow, key, value)
    
    await db.commit()
    await db.refresh(workflow)
    
    return APIResponse(data=WorkflowResponse.model_validate(workflow))


@router.delete("/{workflow_id}", response_model=APIResponse[bool])
async def delete_workflow(
    workflow_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.id == workflow_id)
    result = await db.execute(query)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    await db.delete(workflow)
    await db.commit()
    
    return APIResponse(data=True, message="工作流已删除")


@router.post("/{workflow_id}/run", response_model=APIResponse[WorkflowRunResponse])
async def run_workflow(
    workflow_id: int,
    run_data: WorkflowRunCreate,
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.id == workflow_id)
    result = await db.execute(query)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    if not workflow.is_active:
        raise HTTPException(status_code=400, detail="工作流已禁用")
    
    workflow_run = WorkflowRun(
        workflow_id=workflow.id,
        workflow_name=workflow.name,
        status="pending",
        trigger_type=run_data.trigger_type,
        input_params=run_data.input_params,
        variables=workflow.variables
    )
    db.add(workflow_run)
    await db.commit()
    await db.refresh(workflow_run)
    
    return APIResponse(data=WorkflowRunResponse.model_validate(workflow_run), message="工作流已提交执行")


@router.get("/{workflow_id}/runs", response_model=APIResponse[list[WorkflowRunResponse]])
async def list_workflow_runs(
    workflow_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.id == workflow_id)
    result = await db.execute(query)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    run_query = select(WorkflowRun).where(WorkflowRun.workflow_id == workflow_id)
    
    if status:
        run_query = run_query.where(WorkflowRun.status == status)
    
    run_query = run_query.order_by(WorkflowRun.created_at.desc())
    run_query = run_query.offset((page - 1) * page_size).limit(page_size)
    
    run_result = await db.execute(run_query)
    runs = run_result.scalars().all()
    
    return APIResponse(data=[WorkflowRunResponse.model_validate(r) for r in runs])


@router.put("/{workflow_id}/steps", response_model=APIResponse[list[WorkflowStepResponse]])
async def update_workflow_steps(
    workflow_id: int,
    steps_data: List[WorkflowStepCreate],
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.id == workflow_id).options(selectinload(Workflow.steps))
    result = await db.execute(query)
    workflow = result.scalar_one_or_none()
    
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    for old_step in workflow.steps:
        await db.delete(old_step)
    
    new_steps = []
    for step_data in steps_data:
        step = WorkflowStep(
            workflow_id=workflow.id,
            name=step_data.name,
            step_order=step_data.step_order,
            step_type=step_data.step_type,
            target_task_id=step_data.target_task_id,
            target_workflow_id=step_data.target_workflow_id,
            config=step_data.config,
            input_mapping=step_data.input_mapping,
            output_mapping=step_data.output_mapping,
            condition=step_data.condition,
            loop_config=step_data.loop_config,
            error_handling=step_data.error_handling,
            timeout=step_data.timeout
        )
        db.add(step)
        new_steps.append(step)
    
    await db.commit()
    
    return APIResponse(data=[WorkflowStepResponse.model_validate(s) for s in new_steps])


@router.delete("/{workflow_id}/steps/{step_id}", response_model=APIResponse[bool])
async def delete_workflow_step(
    workflow_id: int,
    step_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(WorkflowStep).where(
        WorkflowStep.id == step_id,
        WorkflowStep.workflow_id == workflow_id
    )
    result = await db.execute(query)
    step = result.scalar_one_or_none()
    
    if not step:
        raise HTTPException(status_code=404, detail="工作流步骤不存在")
    
    await db.delete(step)
    await db.commit()
    
    return APIResponse(data=True, message="步骤已删除")
