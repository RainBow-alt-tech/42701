from datetime import datetime
from typing import Optional
from enum import Enum as PyEnum
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class LogLevel(PyEnum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class TaskLog(Base):
    __tablename__ = "task_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("tasks.id"))
    task_run_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("task_runs.id"))
    workflow_run_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workflow_runs.id"))
    
    step_name: Mapped[Optional[str]] = mapped_column(String(255))
    step_order: Mapped[Optional[int]] = mapped_column(Integer)
    
    level: Mapped[str] = mapped_column(
        SQLEnum(LogLevel),
        default=LogLevel.INFO,
        nullable=False
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[Optional[str]] = mapped_column(Text)
    
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
    
    task: Mapped[Optional["Task"]] = relationship("Task", back_populates="logs")
    task_run: Mapped[Optional["TaskRun"]] = relationship("TaskRun", back_populates="logs")
