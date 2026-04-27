from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import importlib.util
import os
import sys
import traceback
from pathlib import Path

from app.models.script import Script
from app.models.log import TaskLog, LogLevel


class ScriptService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def execute_script(
        self,
        script_id: int,
        input_params: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        query = select(Script).where(Script.id == script_id)
        result = await self.db.execute(query)
        script = result.scalar_one_or_none()
        
        if not script:
            return {"success": False, "error": "脚本不存在"}
        
        if not script.is_active:
            return {"success": False, "error": "脚本已禁用"}
        
        script.usage_count += 1
        await self.db.commit()
        
        try:
            result = await self._run_script_file(
                script.file_path,
                script.entry_point,
                input_params or {},
                timeout or script.parameters.get("timeout", 60) if script.parameters else 60
            )
            
            return {"success": True, "result": result}
            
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
        import asyncio
        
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
