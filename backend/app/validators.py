import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


EMAIL_PATTERN = re.compile(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
)


URL_PATTERN = re.compile(
    r'^https?://'
    r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
    r'localhost|'
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
    r'(?::\d+)?'
    r'(?:/?|[/?]\S+)$',
    re.IGNORECASE
)


CRON_PATTERN = re.compile(
    r'^(\*|([0-9]|1[0-9]|2[0-9]|3[0-9]|4[0-9]|5[0-9])|\*\/[0-9]+|'
    r'([0-9]|1[0-9]|2[0-9]|3[0-9]|4[0-9]|5[0-9])-([0-9]|1[0-9]|2[0-9]|3[0-9]|4[0-9]|5[0-9]))'
    r'\s+(\*|([0-9]|1[0-9]|2[0-3])|\*\/[0-9]+|'
    r'([0-9]|1[0-9]|2[0-3])-([0-9]|1[0-9]|2[0-3]))'
    r'\s+(\*|([1-9]|1[0-9]|2[0-9]|3[0-1])|\*\/[0-9]+|'
    r'([1-9]|1[0-9]|2[0-9]|3[0-1])-([1-9]|1[0-9]|2[0-9]|3[0-1]))'
    r'\s+(\*|(1[0-2]|[1-9])|\*\/[0-9]+|'
    r'(1[0-2]|[1-9])-(1[0-2]|[1-9]))'
    r'\s+(\*|[0-6]|\*\/[0-9]+|'
    r'[0-6]-[0-6])$'
)


def validate_email(email: str) -> bool:
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_PATTERN.match(email.strip()))


def validate_url(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    
    url = url.strip()
    if not URL_PATTERN.match(url):
        try:
            parsed = urlparse(url)
            return bool(parsed.scheme and parsed.netloc)
        except:
            return False
    
    return True


def validate_cron_expression(expression: str) -> bool:
    if not expression or not isinstance(expression, str):
        return False
    
    expression = expression.strip()
    
    if not CRON_PATTERN.match(expression):
        from croniter import croniter
        try:
            croniter(expression)
            return True
        except:
            return False
    
    return True


def validate_json_schema(data: Any, schema: Dict[str, Any]) -> Dict[str, Any]:
    errors = []
    
    if not isinstance(data, dict) and 'type' in schema:
        if schema['type'] == 'object' and not isinstance(data, dict):
            errors.append("数据类型应为 object")
        elif schema['type'] == 'array' and not isinstance(data, list):
            errors.append("数据类型应为 array")
        elif schema['type'] == 'string' and not isinstance(data, str):
            errors.append("数据类型应为 string")
        elif schema['type'] == 'number' and not isinstance(data, (int, float)):
            errors.append("数据类型应为 number")
        elif schema['type'] == 'integer' and not isinstance(data, int):
            errors.append("数据类型应为 integer")
        elif schema['type'] == 'boolean' and not isinstance(data, bool):
            errors.append("数据类型应为 boolean")
    
    if isinstance(data, dict):
        required = schema.get('required', [])
        for field in required:
            if field not in data or data[field] is None:
                errors.append(f"必填字段缺失: {field}")
        
        properties = schema.get('properties', {})
        for field, field_schema in properties.items():
            if field in data and data[field] is not None:
                value = data[field]
                
                if 'type' in field_schema:
                    expected_type = field_schema['type']
                    if expected_type == 'string' and not isinstance(value, str):
                        errors.append(f"字段 '{field}' 类型应为 string")
                    elif expected_type == 'number' and not isinstance(value, (int, float)):
                        errors.append(f"字段 '{field}' 类型应为 number")
                    elif expected_type == 'integer' and not isinstance(value, int):
                        errors.append(f"字段 '{field}' 类型应为 integer")
                    elif expected_type == 'boolean' and not isinstance(value, bool):
                        errors.append(f"字段 '{field}' 类型应为 boolean")
                    elif expected_type == 'array' and not isinstance(value, list):
                        errors.append(f"字段 '{field}' 类型应为 array")
                    elif expected_type == 'object' and not isinstance(value, dict):
                        errors.append(f"字段 '{field}' 类型应为 object")
                
                if isinstance(value, str):
                    if 'minLength' in field_schema and len(value) < field_schema['minLength']:
                        errors.append(f"字段 '{field}' 长度不应小于 {field_schema['minLength']}")
                    if 'maxLength' in field_schema and len(value) > field_schema['maxLength']:
                        errors.append(f"字段 '{field}' 长度不应大于 {field_schema['maxLength']}")
                    if 'pattern' in field_schema:
                        if not re.match(field_schema['pattern'], value):
                            errors.append(f"字段 '{field}' 格式不正确")
                    if 'enum' in field_schema and value not in field_schema['enum']:
                        errors.append(f"字段 '{field}' 应在以下值中: {field_schema['enum']}")
                
                if isinstance(value, (int, float)):
                    if 'minimum' in field_schema and value < field_schema['minimum']:
                        errors.append(f"字段 '{field}' 值不应小于 {field_schema['minimum']}")
                    if 'maximum' in field_schema and value > field_schema['maximum']:
                        errors.append(f"字段 '{field}' 值不应大于 {field_schema['maximum']}")
                
                if isinstance(value, list):
                    if 'minItems' in field_schema and len(value) < field_schema['minItems']:
                        errors.append(f"字段 '{field}' 项数不应小于 {field_schema['minItems']}")
                    if 'maxItems' in field_schema and len(value) > field_schema['maxItems']:
                        errors.append(f"字段 '{field}' 项数不应大于 {field_schema['maxItems']}")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }
