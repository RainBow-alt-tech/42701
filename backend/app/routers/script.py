from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import os
import uuid
from datetime import datetime

from app.database import get_db
from app.models.script import Script
from app.schemas.script import (
    ScriptCreate, ScriptUpdate, ScriptResponse, ScriptListResponse,
    ScriptExecuteRequest
)
from app.schemas.common import APIResponse
from app.config import settings

router = APIRouter()

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts")
os.makedirs(SCRIPTS_DIR, exist_ok=True)


@router.post("", response_model=APIResponse[ScriptResponse])
async def create_script(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    version: str = Form(default="1.0.0"),
    entry_point: str = Form(default="main"),
    is_public: bool = Form(default=False),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    file_extension = os.path.splitext(file.filename)[1]
    if file_extension.lower() != ".py":
        raise HTTPException(status_code=400, detail="只能上传 Python 脚本文件")
    
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(SCRIPTS_DIR, unique_filename)
    
    content = await file.read()
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    module_name = f"scripts.{unique_filename.replace('.py', '')}"
    
    script = Script(
        name=name,
        description=description,
        filename=file.filename,
        file_path=file_path,
        file_size=len(content),
        version=version,
        module_name=module_name,
        entry_point=entry_point,
        is_public=is_public
    )
    
    db.add(script)
    await db.commit()
    await db.refresh(script)
    
    return APIResponse(data=ScriptResponse.model_validate(script))


@router.get("", response_model=APIResponse[ScriptListResponse])
async def list_scripts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    is_active: Optional[bool] = None,
    is_public: Optional[bool] = None,
    keyword: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    query = select(Script)
    
    if is_active is not None:
        query = query.where(Script.is_active == is_active)
    if is_public is not None:
        query = query.where(Script.is_public == is_public)
    if keyword:
        query = query.where(
            (Script.name.contains(keyword)) |
            (Script.description.contains(keyword)) |
            (Script.filename.contains(keyword))
        )
    
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    
    query = query.order_by(Script.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    scripts = result.scalars().all()
    
    return APIResponse(data=ScriptListResponse(
        items=[ScriptResponse.model_validate(s) for s in scripts],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if page_size > 0 else 0
    ))


@router.get("/{script_id}", response_model=APIResponse[ScriptResponse])
async def get_script(
    script_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Script).where(Script.id == script_id)
    result = await db.execute(query)
    script = result.scalar_one_or_none()
    
    if not script:
        raise HTTPException(status_code=404, detail="脚本不存在")
    
    return APIResponse(data=ScriptResponse.model_validate(script))


@router.put("/{script_id}", response_model=APIResponse[ScriptResponse])
async def update_script(
    script_id: int,
    script_data: ScriptUpdate,
    db: AsyncSession = Depends(get_db)
):
    query = select(Script).where(Script.id == script_id)
    result = await db.execute(query)
    script = result.scalar_one_or_none()
    
    if not script:
        raise HTTPException(status_code=404, detail="脚本不存在")
    
    update_data = script_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(script, key, value)
    
    await db.commit()
    await db.refresh(script)
    
    return APIResponse(data=ScriptResponse.model_validate(script))


@router.delete("/{script_id}", response_model=APIResponse[bool])
async def delete_script(
    script_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(Script).where(Script.id == script_id)
    result = await db.execute(query)
    script = result.scalar_one_or_none()
    
    if not script:
        raise HTTPException(status_code=404, detail="脚本不存在")
    
    if os.path.exists(script.file_path):
        os.remove(script.file_path)
    
    await db.delete(script)
    await db.commit()
    
    return APIResponse(data=True, message="脚本已删除")


@router.post("/{script_id}/upload", response_model=APIResponse[ScriptResponse])
async def upload_script_version(
    script_id: int,
    file: UploadFile = File(...),
    version: str = Form(default="1.0.0"),
    db: AsyncSession = Depends(get_db)
):
    query = select(Script).where(Script.id == script_id)
    result = await db.execute(query)
    script = result.scalar_one_or_none()
    
    if not script:
        raise HTTPException(status_code=404, detail="脚本不存在")
    
    file_extension = os.path.splitext(file.filename)[1]
    if file_extension.lower() != ".py":
        raise HTTPException(status_code=400, detail="只能上传 Python 脚本文件")
    
    if os.path.exists(script.file_path):
        os.remove(script.file_path)
    
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(SCRIPTS_DIR, unique_filename)
    
    content = await file.read()
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    module_name = f"scripts.{unique_filename.replace('.py', '')}"
    
    script.filename = file.filename
    script.file_path = file_path
    script.file_size = len(content)
    script.version = version
    script.module_name = module_name
    
    await db.commit()
    await db.refresh(script)
    
    return APIResponse(data=ScriptResponse.model_validate(script), message="脚本版本已更新")
