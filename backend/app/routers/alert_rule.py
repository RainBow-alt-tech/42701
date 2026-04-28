from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.alert_rule import AlertRule, AlertHistory, AlertType, AlertSeverity
from app.schemas.common import APIResponse
from app.schemas.alert_rule import (
    AlertRuleCreate, AlertRuleUpdate, AlertRuleResponse, AlertRuleListResponse,
    AlertHistoryResponse, AlertHistoryListResponse
)

router = APIRouter()


@router.post("", response_model=APIResponse[AlertRuleResponse])
async def create_alert_rule(
    rule_data: AlertRuleCreate,
    db: AsyncSession = Depends(get_db)
):
    rule = AlertRule(
        name=rule_data.name,
        description=rule_data.description,
        alert_type=rule_data.alert_type,
        severity=rule_data.severity,
        task_id=rule_data.task_id,
        task_name_pattern=rule_data.task_name_pattern,
        conditions=rule_data.conditions or {},
        thresholds=rule_data.thresholds or {},
        notification_types=rule_data.notification_types or [],
        recipients=rule_data.recipients or [],
        is_enabled=rule_data.is_enabled,
        quiet_hours=rule_data.quiet_hours,
        cooldown_minutes=rule_data.cooldown_minutes,
        aggregation_window_minutes=rule_data.aggregation_window_minutes,
        aggregation_count=rule_data.aggregation_count
    )
    
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    
    return APIResponse(data=AlertRuleResponse.model_validate(rule))


@router.get("", response_model=APIResponse[AlertRuleListResponse])
async def list_alert_rules(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    is_enabled: Optional[bool] = None,
    severity: Optional[str] = None,
    alert_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertRule)
    
    if is_enabled is not None:
        query = query.where(AlertRule.is_enabled == is_enabled)
    if severity:
        query = query.where(AlertRule.severity == severity)
    if alert_type:
        query = query.where(AlertRule.alert_type == alert_type)
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(AlertRule.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    rules = result.scalars().all()
    
    return APIResponse(data=AlertRuleListResponse(
        items=[AlertRuleResponse.model_validate(r) for r in rules],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{rule_id}", response_model=APIResponse[AlertRuleResponse])
async def get_alert_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertRule).where(AlertRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    
    return APIResponse(data=AlertRuleResponse.model_validate(rule))


@router.put("/{rule_id}", response_model=APIResponse[AlertRuleResponse])
async def update_alert_rule(
    rule_id: int,
    rule_data: AlertRuleUpdate,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertRule).where(AlertRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    
    update_data = rule_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(rule, key, value)
    
    await db.commit()
    await db.refresh(rule)
    
    return APIResponse(data=AlertRuleResponse.model_validate(rule))


@router.delete("/{rule_id}", response_model=APIResponse[bool])
async def delete_alert_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertRule).where(AlertRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    
    await db.delete(rule)
    await db.commit()
    
    return APIResponse(data=True, message="告警规则已删除")


@router.post("/{rule_id}/enable", response_model=APIResponse[AlertRuleResponse])
async def enable_alert_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertRule).where(AlertRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    
    rule.is_enabled = True
    await db.commit()
    await db.refresh(rule)
    
    return APIResponse(data=AlertRuleResponse.model_validate(rule), message="告警规则已启用")


@router.post("/{rule_id}/disable", response_model=APIResponse[AlertRuleResponse])
async def disable_alert_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertRule).where(AlertRule.id == rule_id)
    result = await db.execute(query)
    rule = result.scalar_one_or_none()
    
    if not rule:
        raise HTTPException(status_code=404, detail="告警规则不存在")
    
    rule.is_enabled = False
    await db.commit()
    await db.refresh(rule)
    
    return APIResponse(data=AlertRuleResponse.model_validate(rule), message="告警规则已禁用")


@router.get("/history/list", response_model=APIResponse[AlertHistoryListResponse])
async def list_alert_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    alert_rule_id: Optional[int] = Query(None, ge=1),
    task_id: Optional[int] = Query(None, ge=1),
    severity: Optional[str] = None,
    is_acknowledged: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertHistory)
    
    if alert_rule_id:
        query = query.where(AlertHistory.alert_rule_id == alert_rule_id)
    if task_id:
        query = query.where(AlertHistory.task_id == task_id)
    if severity:
        query = query.where(AlertHistory.severity == severity)
    if is_acknowledged is not None:
        query = query.where(AlertHistory.is_acknowledged == is_acknowledged)
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(AlertHistory.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    histories = result.scalars().all()
    
    return APIResponse(data=AlertHistoryListResponse(
        items=[AlertHistoryResponse.model_validate(h) for h in histories],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.post("/history/{history_id}/acknowledge", response_model=APIResponse[AlertHistoryResponse])
async def acknowledge_alert(
    history_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(AlertHistory).where(AlertHistory.id == history_id)
    result = await db.execute(query)
    history = result.scalar_one_or_none()
    
    if not history:
        raise HTTPException(status_code=404, detail="告警历史不存在")
    
    history.is_acknowledged = True
    history.acknowledged_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(history)
    
    return APIResponse(data=AlertHistoryResponse.model_validate(history), message="告警已确认")
