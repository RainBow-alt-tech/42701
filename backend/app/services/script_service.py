from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import selectinload
import importlib.util
import os
import sys
import traceback
import uuid
from pathlib import Path

from app.models.script import Script
from app.models.script_version import ScriptVersion
from app.models.log import TaskLog, LogLevel


class ScriptService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def execute_script(
        self,
        script_id: int,
        input_params: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None,
        version: Optional[str] = None
    ) -> Dict[str, Any]:
        query = select(Script).where(Script.id == script_id)
        result = await self.db.execute(query)
        script = result.scalar_one_or_none()
        
        if not script:
            return {"success": False, "error": "脚本不存在"}
        
        if not script.is_active:
            return {"success": False, "error": "脚本已禁用"}
        
        file_path = script.file_path
        entry_point = script.entry_point
        
        if version:
            version_query = select(ScriptVersion).where(
                ScriptVersion.script_id == script_id,
                ScriptVersion.version == version
            )
            version_result = await self.db.execute(version_query)
            script_version = version_result.scalar_one_or_none()
            
            if script_version:
                file_path = script_version.file_path
                entry_point = script_version.entry_point
        
        script.usage_count += 1
        await self.db.commit()
        
        try:
            result = await self._run_script_file(
                file_path,
                entry_point,
                input_params or {},
                timeout or script.parameters.get("timeout", 60) if script.parameters else 60
            )
            
            return {"success": True, "result": result, "version": version or script.version}
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "traceback": traceback.format_exc()
            }
    
    async def _run_script_file(
        self,
        file_path: str,
        entry_point: str,
        input_params: Dict[str, Any],
        timeout: int
    ) -> Any:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"脚本文件不存在: {file_path}")
        
        script_dir = os.path.dirname(file_path)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        
        module_name = os.path.splitext(os.path.basename(file_path))[0]
        
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None:
            raise ImportError(f"无法加载脚本模块: {file_path}")
        
        module = importlib.util.module_from_spec(spec)
        
        sys.modules[module_name] = module
        
        spec.loader.exec_module(module)
        
        main_func = getattr(module, entry_point, None)
        
        if main_func is None:
            raise AttributeError(f"脚本中未找到入口函数: {entry_point}")
        
        result = main_func(input_params)
        
        return result
    
    async def validate_script(self, file_path: str) -> Dict[str, Any]:
        try:
            import ast
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            ast.parse(content)
            
            return {"valid": True, "message": "脚本语法正确"}
            
        except SyntaxError as e:
            return {
                "valid": False,
                "message": f"语法错误: {e.msg}",
                "line": e.lineno,
                "offset": e.offset
            }
        except Exception as e:
            return {"valid": False, "message": str(e)}
    
    async def list_available_scripts(
        self,
        is_active: Optional[bool] = None,
        is_public: Optional[bool] = None
    ) -> List[Script]:
        query = select(Script)
        
        if is_active is not None:
            query = query.where(Script.is_active == is_active)
        if is_public is not None:
            query = query.where(Script.is_public == is_public)
        
        query = query.order_by(Script.created_at.desc())
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_script_versions(
        self,
        script_id: int
    ) -> List[ScriptVersion]:
        query = select(ScriptVersion).where(
            ScriptVersion.script_id == script_id
        ).order_by(ScriptVersion.created_at.desc())
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def save_new_version(
        self,
        script: Script,
        file_path: str,
        filename: str,
        file_size: int,
        version: str,
        change_log: Optional[str] = None,
        entry_point: str = "main"
    ) -> ScriptVersion:
        old_version = ScriptVersion(
            script_id=script.id,
            version=script.version,
            filename=script.filename,
            file_path=script.file_path,
            file_size=script.file_size,
            module_name=script.module_name,
            entry_point=script.entry_point,
            parameters=script.parameters,
            variables=script.variables,
            is_active=script.is_active,
            change_log="自动保存的前一版本"
        )
        self.db.add(old_version)
        await self.db.flush()
        
        unique_filename = f"{uuid.uuid4()}.py"
        module_name = f"scripts.{unique_filename.replace('.py', '')}"
        
        new_version = ScriptVersion(
            script_id=script.id,
            version=version,
            filename=filename,
            file_path=file_path,
            file_size=file_size,
            module_name=module_name,
            entry_point=entry_point,
            is_active=True,
            change_log=change_log
        )
        self.db.add(new_version)
        
        script.version = version
        script.filename = filename
        script.file_path = file_path
        script.file_size = file_size
        script.module_name = module_name
        script.entry_point = entry_point
        
        await self.db.commit()
        
        return new_version
    
    async def rollback_to_version(
        self,
        script_id: int,
        version_id: int
    ) -> Dict[str, Any]:
        version_query = select(ScriptVersion).where(
            ScriptVersion.id == version_id,
            ScriptVersion.script_id == script_id
        )
        version_result = await self.db.execute(version_query)
        target_version = version_result.scalar_one_or_none()
        
        if not target_version:
            return {"success": False, "error": "目标版本不存在"}
        
        script_query = select(Script).where(Script.id == script_id)
        script_result = await self.db.execute(script_query)
        script = script_result.scalar_one_or_none()
        
        if not script:
            return {"success": False, "error": "脚本不存在"}
        
        old_version = ScriptVersion(
            script_id=script.id,
            version=script.version,
            filename=script.filename,
            file_path=script.file_path,
            file_size=script.file_size,
            module_name=script.module_name,
            entry_point=script.entry_point,
            parameters=script.parameters,
            variables=script.variables,
            is_active=script.is_active,
            change_log=f"回滚前版本，从 {script.version} 回滚到 {target_version.version}"
        )
        self.db.add(old_version)
        
        script.version = target_version.version
        script.filename = target_version.filename
        script.file_path = target_version.file_path
        script.file_size = target_version.file_size
        script.module_name = target_version.module_name
        script.entry_point = target_version.entry_point
        script.parameters = target_version.parameters
        script.variables = target_version.variables
        
        await self.db.commit()
        
        return {
            "success": True,
            "message": f"已回滚到版本 {target_version.version}",
            "version": target_version.version
        }
    
    async def compare_versions(
        self,
        script_id: int,
        version_id1: int,
        version_id2: int
    ) -> Dict[str, Any]:
        query = select(ScriptVersion).where(
            ScriptVersion.script_id == script_id,
            ScriptVersion.id.in_([version_id1, version_id2])
        )
        result = await self.db.execute(query)
        versions = {v.id: v for v in result.scalars().all()}
        
        if version_id1 not in versions or version_id2 not in versions:
            return {"success": False, "error": "指定的版本不存在"}
        
        v1 = versions[version_id1]
        v2 = versions[version_id2]
        
        content1 = ""
        content2 = ""
        
        if os.path.exists(v1.file_path):
            with open(v1.file_path, 'r', encoding='utf-8') as f:
                content1 = f.read()
        
        if os.path.exists(v2.file_path):
            with open(v2.file_path, 'r', encoding='utf-8') as f:
                content2 = f.read()
        
        differences = []
        lines1 = content1.split('\n')
        lines2 = content2.split('\n')
        
        import difflib
        diff = difflib.unified_diff(
            lines1,
            lines2,
            fromfile=f"版本 {v1.version}",
            tofile=f"版本 {v2.version}",
            lineterm='',
            n=3
        )
        
        diff_lines = list(diff)
        
        return {
            "success": True,
            "version1": {
                "id": v1.id,
                "version": v1.version,
                "created_at": v1.created_at.isoformat() if v1.created_at else None,
                "change_log": v1.change_log
            },
            "version2": {
                "id": v2.id,
                "version": v2.version,
                "created_at": v2.created_at.isoformat() if v2.created_at else None,
                "change_log": v2.change_log
            },
            "diff": diff_lines,
            "differences": {
                "lines_added": sum(1 for line in diff_lines if line.startswith('+')),
                "lines_removed": sum(1 for line in diff_lines if line.startswith('-')),
                "lines_changed": sum(1 for line in diff_lines if line.startswith('@'))
            }
        }
