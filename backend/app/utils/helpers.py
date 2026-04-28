import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import re


def generate_id() -> str:
    return str(uuid.uuid4())


def format_datetime(dt: Optional[datetime], format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    if dt is None:
        return ""
    return dt.strftime(format_str)


def parse_datetime(date_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> Optional[datetime]:
    try:
        return datetime.strptime(date_str, format_str)
    except (ValueError, TypeError):
        return None


def safe_eval(expression: str, locals_dict: Dict[str, Any] = None) -> Any:
    safe_builtins = {
        'True': True,
        'False': False,
        'None': None,
        'int': int,
        'float': float,
        'str': str,
        'bool': bool,
        'list': list,
        'dict': dict,
        'tuple': tuple,
        'len': len,
        'min': min,
        'max': max,
        'sum': sum,
        'abs': abs,
        'round': round,
        'sorted': sorted,
        'reversed': reversed,
        'range': range,
        'isinstance': isinstance,
    }
    
    try:
        result = eval(
            expression,
            {"__builtins__": safe_builtins},
            locals_dict or {}
        )
        return result
    except Exception:
        return None


def dict_merge(base_dict: Dict, *merge_dicts: Dict) -> Dict:
    result = base_dict.copy()
    
    for merge_dict in merge_dicts:
        for key, value in merge_dict.items():
            if (
                key in result and
                isinstance(result[key], dict) and
                isinstance(value, dict)
            ):
                result[key] = dict_merge(result[key], value)
            else:
                result[key] = value
    
    return result


def flatten_dict(d: Dict, parent_key: str = '', sep: str = '.') -> Dict:
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def unflatten_dict(d: Dict, sep: str = '.') -> Dict:
    result = {}
    for key, value in d.items():
        keys = key.split(sep)
        current = result
        
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        current[keys[-1]] = value
    
    return result
