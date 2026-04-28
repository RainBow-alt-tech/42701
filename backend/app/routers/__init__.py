from app.routers.task import router as task_router
from app.routers.workflow import router as workflow_router
from app.routers.schedule import router as schedule_router
from app.routers.script import router as script_router
from app.routers.log import router as log_router
from app.routers.notification import router as notification_router
from app.routers.system import router as system_router
from app.routers.alert_rule import router as alert_rule_router
from app.routers.stats import router as stats_router

__all__ = [
    "task_router",
    "workflow_router",
    "schedule_router",
    "script_router",
    "log_router",
    "notification_router",
    "system_router",
    "alert_rule_router",
    "stats_router"
]
