from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import os
import uuid
from datetime import datetime

from app.database import get_db
from app.models.script import Script
from app.models.script_version import ScriptVersion
from app.schemas.script import (
    ScriptCreate, ScriptUpdate, ScriptResponse, ScriptListResponse,
    ScriptExecuteRequest, ScriptVersionResponse, ScriptVersionCompareResponse
)
from app.schemas.common import APIResponse
from app.services.script_service import ScriptService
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
    
    script_service = ScriptService(db)
    new_version = await script_service.save_new_version(
        script=script,
        file_path=file_path,
        filename=file.filename,
        file_size=len(content),
        version=version,
        entry_point=script.entry_point
    )
    
    return APIResponse(data=ScriptResponse.model_validate(script), message="脚本版本已更新")


@router.get("/{script_id}/versions", response_model=APIResponse[List[ScriptVersionResponse]])
async def list_script_versions(
    script_id: int,
    db: AsyncSession = Depends(get_db)
):
    script_service = ScriptService(db)
    versions = await script_service.get_script_versions(script_id)
    
    return APIResponse(data=[ScriptVersionResponse.model_validate(v) for v in versions])


@router.post("/{script_id}/versions/{version_id}/rollback", response_model=APIResponse[dict])
async def rollback_script_version(
    script_id: int,
    version_id: int,
    db: AsyncSession = Depends(get_db)
):
    script_service = ScriptService(db)
    result = await script_service.rollback_to_version(script_id, version_id)
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])
    
    return APIResponse(data=result, message=result["message"])


@router.get("/{script_id}/versions/compare", response_model=APIResponse[ScriptVersionCompareResponse])
async def compare_script_versions(
    script_id: int,
    version_id1: int = Query(..., ge=1),
    version_id2: int = Query(..., ge=1),
    db: AsyncSession = Depends(get_db)
):
    script_service = ScriptService(db)
    result = await script_service.compare_versions(script_id, version_id1, version_id2)
    
    return APIResponse(data=ScriptVersionCompareResponse(**result))


@router.get("/{script_id}/versions/{version_id}", response_model=APIResponse[ScriptVersionResponse])
async def get_script_version(
    script_id: int,
    version_id: int,
    db: AsyncSession = Depends(get_db)
):
    query = select(ScriptVersion).where(
        ScriptVersion.id == version_id,
        ScriptVersion.script_id == script_id
    )
    result = await db.execute(query)
    version = result.scalar_one_or_none()
    
    if not version:
        raise HTTPException(status_code=404, detail="版本不存在")
    
    return APIResponse(data=ScriptVersionResponse.model_validate(version))
