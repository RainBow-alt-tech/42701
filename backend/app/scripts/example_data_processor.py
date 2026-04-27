from typing import Dict, Any, List
import re
import json


def main(params: Dict[str, Any]) -> Dict[str, Any]:
    data = params.get("data")
    operation = params.get("operation", "filter")
    
    if data is None:
        return {
            "success": False,
            "error": "data 参数缺失"
        }
    
    try:
        if operation == "filter":
            result = filter_data(data, params)
        elif operation == "transform":
            result = transform_data(data, params)
        elif operation == "aggregate":
            result = aggregate_data(data, params)
        elif operation == "validate":
            result = validate_data(data, params)
        elif operation == "flatten":
            result = flatten_data(data, params)
        elif operation == "sort":
            result = sort_data(data, params)
        else:
            return {
                "success": False,
                "error": f"不支持的操作: {operation}"
            }
        
        return {
            "success": True,
            "data": result
        }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def filter_data(data: List[Dict], params: Dict) -> List[Dict]:
    condition = params.get("condition")
    
    if not condition:
        return data
    
    def match_item(item: Dict) -> bool:
        try:
            return eval(condition, {"__builtins__": {}}, item)
        except:
            return False
    
    return [item for item in data if match_item(item)]


def transform_data(data: List[Dict], params: Dict) -> List[Dict]:
    mapping = params.get("mapping", {})
    
    if not mapping:
        return data
    
    result = []
    for item in data:
        new_item = {}
        for new_key, value_expr in mapping.items():
            if isinstance(value_expr, str):
                if value_expr.startswith("="):
                    try:
                        new_item[new_key] = eval(value_expr[1:], {"__builtins__": {}}, item)
                    except:
                        new_item[new_key] = None
                else:
                    new_item[new_key] = item.get(value_expr)
            else:
                new_item[new_key] = value_expr
        result.append(new_item)
    
    return result


def aggregate_data(data: List[Dict], params: Dict) -> Dict:
    group_by = params.get("group_by")
    aggregations = params.get("aggregations", [])
    
    if not isinstance(data, list):
        return {}
    
    if not group_by:
        result = {}
        for agg in aggregations:
            agg_type = agg.get("type")
            field = agg.get("field")
            alias = agg.get("alias", f"{agg_type}_{field}")
            
            if agg_type == "count":
                result[alias] = len(data)
            elif agg_type == "sum" and field:
                result[alias] = sum(item.get(field, 0) for item in data if isinstance(item.get(field), (int, float)))
            elif agg_type == "avg" and field:
                values = [item.get(field, 0) for item in data if isinstance(item.get(field), (int, float))]
                result[alias] = sum(values) / len(values) if values else 0
            elif agg_type == "min" and field:
                values = [item.get(field) for item in data if item.get(field) is not None]
                result[alias] = min(values) if values else None
            elif agg_type == "max" and field:
                values = [item.get(field) for item in data if item.get(field) is not None]
                result[alias] = max(values) if values else None
        
        return result
    
    groups = {}
    for item in data:
        key = item.get(group_by)
        if key not in groups:
            groups[key] = []
        groups[key].append(item)
    
    result = []
    for key, items in groups.items():
        group_result = {group_by: key}
        for agg in aggregations:
            agg_type = agg.get("type")
            field = agg.get("field")
            alias = agg.get("alias", f"{agg_type}_{field}")
            
            if agg_type == "count":
                group_result[alias] = len(items)
            elif agg_type == "sum" and field:
                group_result[alias] = sum(item.get(field, 0) for item in items if isinstance(item.get(field), (int, float)))
            elif agg_type == "avg" and field:
                values = [item.get(field, 0) for item in items if isinstance(item.get(field), (int, float))]
                group_result[alias] = sum(values) / len(values) if values else 0
        result.append(group_result)
    
    return result


def validate_data(data: Dict, params: Dict) -> Dict:
    schema = params.get("schema", {})
    errors = []
    
    if not isinstance(data, dict):
        return {"valid": False, "errors": ["数据类型应为 object"]}
    
    required = schema.get("required", [])
    for field in required:
        if field not in data or data[field] is None:
            errors.append(f"必填字段缺失: {field}")
    
    properties = schema.get("properties", {})
    for field, field_schema in properties.items():
        if field in data and data[field] is not None:
            value = data[field]
            
            if "type" in field_schema:
                expected_type = field_schema["type"]
                if expected_type == "string" and not isinstance(value, str):
                    errors.append(f"字段 '{field}' 类型应为 string")
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    errors.append(f"字段 '{field}' 类型应为 number")
                elif expected_type == "integer" and not isinstance(value, int):
                    errors.append(f"字段 '{field}' 类型应为 integer")
                elif expected_type == "array" and not isinstance(value, list):
                    errors.append(f"字段 '{field}' 类型应为 array")
                elif expected_type == "object" and not isinstance(value, dict):
                    errors.append(f"字段 '{field}' 类型应为 object")
            
            if isinstance(value, str):
                if "pattern" in field_schema and not re.match(field_schema["pattern"], value):
                    errors.append(f"字段 '{field}' 格式不正确")
                if "enum" in field_schema and value not in field_schema["enum"]:
                    errors.append(f"字段 '{field}' 应在以下值中: {field_schema['enum']}")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


def flatten_data(data: Dict, params: Dict) -> Dict:
    sep = params.get("separator", ".")
    result = {}
    
    def _flatten(d: Dict, parent_key: str = ""):
        for key, value in d.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else key
            if isinstance(value, dict):
                _flatten(value, new_key)
            else:
                result[new_key] = value
    
    if isinstance(data, dict):
        _flatten(data)
    return result


def sort_data(data: List[Dict], params: Dict) -> List[Dict]:
    sort_by = params.get("sort_by")
    order = params.get("order", "asc")
    
    if not sort_by or not isinstance(data, list):
        return data
    
    def get_key(item: Dict):
        return item.get(sort_by)
    
    reverse = order.lower() == "desc"
    
    try:
        return sorted(data, key=get_key, reverse=reverse)
    except:
        return data
