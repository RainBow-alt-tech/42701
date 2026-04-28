from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import init_db
from app.routers import (
    task_router,
    workflow_router,
    schedule_router,
    script_router,
    log_router,
    notification_router,
    system_router,
    alert_rule_router,
    stats_router
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="PyFlow 智能任务自动化平台 - 支持任务编排、定时执行、数据采集、脚本管理等功能",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL] if settings.FRONTEND_URL else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.status_code,
            "message": exc.detail,
            "data": None
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": "请求参数验证失败",
            "data": exc.errors()
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": str(exc) if settings.DEBUG else "服务器内部错误",
            "data": None
        }
    )


app.include_router(task_router, prefix="/api/tasks", tags=["任务管理"])
app.include_router(workflow_router, prefix="/api/workflows", tags=["工作流管理"])
app.include_router(schedule_router, prefix="/api/schedules", tags=["定时任务"])
app.include_router(script_router, prefix="/api/scripts", tags=["脚本管理"])
app.include_router(log_router, prefix="/api/logs", tags=["日志监控"])
app.include_router(notification_router, prefix="/api/notifications", tags=["通知管理"])
app.include_router(system_router, prefix="/api/system", tags=["系统管理"])
app.include_router(alert_rule_router, prefix="/api/alert-rules", tags=["告警规则"])
app.include_router(stats_router, prefix="/api/stats", tags=["统计分析"])


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
