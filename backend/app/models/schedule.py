from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import String, Text, Integer, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("tasks.id"), nullable=False)
    workflow_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("workflows.id"))
    
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    schedule_type: Mapped[str] = mapped_column(
        String(20),
        default="cron",
        nullable=False
    )
    
    cron_expression: Mapped[Optional[str]] = mapped_column(String(100))
    interval_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    specific_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    max_runs: Mapped[Optional[int]] = mapped_column(Integer)
    current_run_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    next_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    
    input_params: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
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

    task: Mapped["Task"] = relationship("Task", back_populates="schedules")
