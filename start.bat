@echo off
chcp 65001 >nul
title PyFlow 智能任务自动化平台

echo ========================================
echo   PyFlow 智能任务自动化平台
echo   一键启动脚本
echo ========================================
echo.

set PROJECT_DIR=%~dp0
set BACKEND_DIR=%PROJECT_DIR%backend
set FRONTEND_DIR=%PROJECT_DIR%frontend

cd /d "%PROJECT_DIR%"

echo [1/5] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)
echo [OK] Python 环境正常

echo.
echo [2/5] 检查 Redis 服务...
redis-cli ping >nul 2>&1
if errorlevel 1 (
    echo [警告] Redis 服务未运行，定时任务和 Celery 将无法正常工作
    echo 请确保已安装 Redis 并启动服务
) else (
    echo [OK] Redis 服务正常
)

echo.
echo [3/5] 安装后端依赖...
cd /d "%BACKEND_DIR%"
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)
echo 激活虚拟环境...
call venv\Scripts\activate.bat
echo 安装依赖包...
pip install -r requirements.txt -q
echo [OK] 后端依赖安装完成

echo.
echo [4/5] 检查环境配置...
if not exist ".env" (
    echo 创建 .env 配置文件...
    copy .env.example .env
    echo [提示] 请编辑 backend\.env 文件配置数据库和 Redis 连接
) else (
    echo [OK] 配置文件已存在
)

echo.
echo [5/5] 启动服务...
echo.
echo ========================================
echo   服务即将启动
echo   - 后端 API: http://localhost:8000
echo   - API 文档: http://localhost:8000/docs
echo   - 前端页面: http://localhost:5173
echo ========================================
echo.
echo 请选择启动方式:
echo   [1] 仅启动后端 API
echo   [2] 启动后端 + Celery Worker
echo   [3] 启动后端 + Celery Worker + Celery Beat
echo   [4] 启动全部 (后端 + Worker + Beat + Flower)
echo   [5] 安装前端依赖并启动前端
echo   [0] 退出
echo.

set /p choice="请输入选项 (0-5): "

if "%choice%"=="0" (
    echo 退出
    exit /b 0
)

if "%choice%"=="1" (
    echo 启动后端 API...
    cd /d "%BACKEND_DIR%"
    call venv\Scripts\activate.bat
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
)

if "%choice%"=="2" (
    echo 启动后端 API 和 Celery Worker...
    start "Celery Worker" cmd /k "cd /d %BACKEND_DIR% && call venv\Scripts\activate.bat && celery -A app.celery_app worker -P solo -l info"
    cd /d "%BACKEND_DIR%"
    call venv\Scripts\activate.bat
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
)

if "%choice%"=="3" (
    echo 启动后端 API、Celery Worker 和 Beat...
    start "Celery Worker" cmd /k "cd /d %BACKEND_DIR% && call venv\Scripts\activate.bat && celery -A app.celery_app worker -P solo -l info"
    start "Celery Beat" cmd /k "cd /d %BACKEND_DIR% && call venv\Scripts\activate.bat && celery -A app.celery_app beat -l info"
    cd /d "%BACKEND_DIR%"
    call venv\Scripts\activate.bat
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
)

if "%choice%"=="4" (
    echo 启动全部服务...
    start "Celery Worker" cmd /k "cd /d %BACKEND_DIR% && call venv\Scripts\activate.bat && celery -A app.celery_app worker -P solo -l info"
    start "Celery Beat" cmd /k "cd /d %BACKEND_DIR% && call venv\Scripts\activate.bat && celery -A app.celery_app beat -l info"
    start "Celery Flower" cmd /k "cd /d %BACKEND_DIR% && call venv\Scripts\activate.bat && celery -A app.celery_app flower"
    cd /d "%BACKEND_DIR%"
    call venv\Scripts\activate.bat
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
)

if "%choice%"=="5" (
    echo 检查 Node.js 环境...
    node --version >nul 2>&1
    if errorlevel 1 (
        echo [错误] 未检测到 Node.js，请先安装 Node.js 18+
        pause
        exit /b 1
    )
    echo [OK] Node.js 环境正常
    
    echo.
    echo 安装前端依赖...
    cd /d "%FRONTEND_DIR%"
    npm install
    echo [OK] 前端依赖安装完成
    
    echo.
    echo 启动前端开发服务器...
    npm run dev
)

pause
