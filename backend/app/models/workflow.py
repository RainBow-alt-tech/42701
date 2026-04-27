from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Text, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    timeout: Mapped[int] = mapped_column(Integer, default=7200, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    variables: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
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

    steps: Mapped[List["WorkflowStep"]] = relationship(
        "WorkflowStep",
        back_populates="workflow",
        cascade="all, delete-orphan"
    )
    runs: Mapped[List["WorkflowRun"]] = relationship(
        "WorkflowRun",
        back_populates="workflow",
        cascade="all, delete-orphan"
    )


class WorkflowStep(Base):
    __tablename__ = "workflow_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflows.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[str] = mapped_column(String(50), nullable=False)
    
    target_task_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("tasks.id"))
    target_workflow_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workflows.id"))
    
    config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    input_mapping: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON)
    output_mapping: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON)
    
    condition: Mapped[Optional[str]] = mapped_column(Text)
    loop_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    error_handling: Mapped[str] = mapped_column(
        String(20),
        default="stop",
        nullable=False
    )
    timeout: Mapped[Optional[int]] = mapped_column(Integer)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="steps")


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    workflow_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflows.id"), nullable=False)
    workflow_name: Mapped[str] = mapped_column(String(255), nullable=False)
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )
    trigger_type: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)
    input_params: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    variables: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    step_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="runs")
