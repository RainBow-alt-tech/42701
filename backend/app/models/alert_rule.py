from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum as PyEnum
from sqlalchemy import String, Text, Integer, Boolean, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AlertType(PyEnum):
    TASK_FAILED = "task_failed"
    TASK_TIMEOUT = "task_timeout"
    TASK_RERUN = "task_rerun"
    WORKFLOW_FAILED = "workflow_failed"
    HIGH_ERROR_RATE = "high_error_rate"
    LOW_SUCCESS_RATE = "low_success_rate"
    LONG_RUNNING = "long_running"


class AlertSeverity(PyEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    alert_type: Mapped[str] = mapped_column(
        SQLEnum(AlertType),
        nullable=False
    )
    
    severity: Mapped[str] = mapped_column(
        SQLEnum(AlertSeverity),
        default=AlertSeverity.MEDIUM.value,
        nullable=False
    )
    
    task_id: Mapped[Optional[int]] = mapped_column(Integer)
    task_name_pattern: Mapped[Optional[str]] = mapped_column(String(500))
    
    conditions: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    thresholds: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    notification_types: Mapped[List[str]] = mapped_column(JSON, default=list)
    recipients: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    quiet_hours: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    cooldown_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    aggregation_window_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    aggregation_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )


class AlertHistory(Base):
    __tablename__ = "alert_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    alert_rule_id: Mapped[Optional[int]] = mapped_column(Integer)
    alert_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    
    task_id: Mapped[Optional[int]] = mapped_column(Integer)
    task_run_id: Mapped[Optional[int]] = mapped_column(Integer)
    task_name: Mapped[Optional[str]] = mapped_column(String(255))
    
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    notification_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )
    
    is_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    acknowledged_by: Mapped[Optional[str]] = mapped_column(String(255))
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
