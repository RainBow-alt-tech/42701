from typing import Any, Dict, List, Optional, Union
import re
import json
from datetime import datetime
from decimal import Decimal


class DataProcessor:
    def __init__(self):
        pass
    
    def transform_data(
        self,
        data: Any,
        transform_rules: List[Dict[str, Any]]
    ) -> Any:
        result = data
        
        for rule in transform_rules:
            rule_type = rule.get('type', '')
            
            if rule_type == 'select':
                result = self._select_fields(result, rule.get('fields', []))
            elif rule_type == 'rename':
                result = self._rename_fields(result, rule.get('mapping', {}))
            elif rule_type == 'filter':
                result = self._filter_data(result, rule.get('condition', ''))
            elif rule_type == 'map':
                result = self._map_values(result, rule.get('expression', ''))
            elif rule_type == 'sort':
                result = self._sort_data(result, rule.get('field', ''), rule.get('order', 'asc'))
            elif rule_type == 'group':
                result = self._group_data(result, rule.get('group_by', ''), rule.get('aggregations', []))
            elif rule_type == 'join':
                result = self._join_data(result, rule.get('other_data', []), rule.get('join_key', ''))
            elif rule_type == 'format':
                result = self._format_fields(result, rule.get('formatting', {}))
            elif rule_type == 'extract':
                result = self._extract_values(result, rule.get('patterns', {}))
        
        return result
    
    def _select_fields(self, data: Any, fields: List[str]) -> Any:
        if isinstance(data, dict):
            return {k: data.get(k) for k in fields if k in data}
        elif isinstance(data, list):
            return [self._select_fields(item, fields) if isinstance(item, dict) else item for item in data]
        return data
    
    def _rename_fields(self, data: Any, mapping: Dict[str, str]) -> Any:
        if isinstance(data, dict):
            return {mapping.get(k, k): v for k, v in data.items()}
        elif isinstance(data, list):
            return [self._rename_fields(item, mapping) if isinstance(item, dict) else item for item in data]
        return data
    
    def _filter_data(self, data: Any, condition: str) -> Any:
        if not isinstance(data, list):
            return data
        
        filtered = []
        for item in data:
            if isinstance(item, dict):
                try:
                    if eval(condition, {"__builtins__": {}}, item):
                        filtered.append(item)
                except:
                    pass
            else:
                filtered.append(item)
        
        return filtered
    
    def _map_values(self, data: Any, expression: str) -> Any:
        if not isinstance(data, list):
            return data
        
        result = []
        for item in data:
            if isinstance(item, dict):
                try:
                    mapped = eval(expression, {"__builtins__": {}}, item)
                    result.append(mapped)
                except:
                    result.append(item)
            else:
                result.append(item)
        
        return result
    
    def _sort_data(self, data: Any, field: str, order: str) -> Any:
        if not isinstance(data, list) or not field:
            return data
        
        def get_key(item):
            if isinstance(item, dict):
                return item.get(field)
            return item
        
        reverse = order.lower() == 'desc'
        
        try:
            return sorted(data, key=get_key, reverse=reverse)
        except:
            return data
    
    def _group_data(
        self,
        data: Any,
        group_by: str,
        aggregations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        if not isinstance(data, list) or not group_by:
            return data
        
        groups = {}
        for item in data:
            if isinstance(item, dict):
                key = item.get(group_by)
                if key not in groups:
                    groups[key] = []
                groups[key].append(item)
        
        result = []
        for key, items in groups.items():
            group_result = {group_by: key}
            
            for agg in aggregations:
                agg_type = agg.get('type', 'count')
                agg_field = agg.get('field')
                agg_name = agg.get('alias', f"{agg_type}_{agg_field or 'items'}")
                
                if agg_type == 'count':
                    group_result[agg_name] = len(items)
                elif agg_type == 'sum' and agg_field:
                    group_result[agg_name] = sum(
                        item.get(agg_field, 0) for item in items
                        if isinstance(item, dict) and isinstance(item.get(agg_field), (int, float))
                    )
                elif agg_type == 'avg' and agg_field:
                    values = [
                        item.get(agg_field, 0) for item in items
                        if isinstance(item, dict) and isinstance(item.get(agg_field), (int, float))
                    ]
                    group_result[agg_name] = sum(values) / len(values) if values else 0
                elif agg_type == 'min' and agg_field:
                    values = [
                        item.get(agg_field) for item in items
                        if isinstance(item, dict) and item.get(agg_field) is not None
                    ]
                    group_result[agg_name] = min(values) if values else None
                elif agg_type == 'max' and agg_field:
                    values = [
                        item.get(agg_field) for item in items
                        if isinstance(item, dict) and item.get(agg_field) is not None
                    ]
                    group_result[agg_name] = max(values) if values else None
                elif agg_type == 'list' and agg_field:
                    group_result[agg_name] = [
                        item.get(agg_field) for item in items
                        if isinstance(item, dict)
                    ]
            
            result.append(group_result)
        
        return result
    
    def _join_data(self, data: Any, other_data: List, join_key: str) -> Any:
        if not isinstance(data, list) or not isinstance(other_data, list) or not join_key:
            return data
        
        other_index = {}
        for item in other_data:
            if isinstance(item, dict):
                key = item.get(join_key)
                if key:
                    other_index[key] = item
        
        result = []
        for item in data:
            if isinstance(item, dict):
                key = item.get(join_key)
                if key and key in other_index:
                    joined = {**item, **other_index[key]}
                    result.append(joined)
                else:
                    result.append(item)
            else:
                result.append(item)
        
        return result
    
    def _format_fields(self, data: Any, formatting: Dict[str, str]) -> Any:
        if isinstance(data, dict):
            result = {}
            for k, v in data.items():
                if k in formatting:
                    result[k] = self._format_value(v, formatting[k])
                else:
                    result[k] = v
            return result
        elif isinstance(data, list):
            return [self._format_fields(item, formatting) for item in data]
        return data
    
    def _format_value(self, value: Any, format_string: str) -> Any:
        try:
            if isinstance(value, (int, float)):
                return format_string.format(value)
            elif isinstance(value, datetime):
                return value.strftime(format_string)
            else:
                return format_string.format(value)
        except:
            return value
    
    def _extract_values(self, data: Any, patterns: Dict[str, str]) -> Any:
        if isinstance(data, dict):
            result = {}
            for k, v in data.items():
                result[k] = v
            
            for field_name, pattern in patterns.items():
                if isinstance(data.get(field_name), str):
                    matches = re.findall(pattern, data[field_name])
                    result[f"extracted_{field_name}"] = matches[0] if matches else None
            return result
        elif isinstance(data, list):
            return [self._extract_values(item, patterns) for item in data]
        return data
    
    def clean_data(self, data: Any, rules: Dict[str, Any]) -> Any:
        if isinstance(data, dict):
            result = {}
            for k, v in data.items():
                if v is None and rules.get('remove_nulls'):
                    continue
                
                if isinstance(v, str):
                    if rules.get('strip_whitespace'):
                        v = v.strip()
                    if rules.get('to_lowercase'):
                        v = v.lower()
                    if rules.get('to_uppercase'):
                        v = v.upper()
                
                result[k] = v
            return result
        
        elif isinstance(data, list):
            return [self.clean_data(item, rules) for item in data]
        
        return data
    
    def validate_data(self, data: Any, schema: Dict[str, Any]) -> Dict[str, Any]:
        errors = []
        
        if isinstance(data, dict):
            required_fields = schema.get('required', [])
            for field in required_fields:
                if field not in data or data[field] is None:
                    errors.append(f"必填字段缺失: {field}")
            
            field_types = schema.get('types', {})
            for field, expected_type in field_types.items():
                if field in data and data[field] is not None:
                    actual_type = type(data[field]).__name__
                    if actual_type != expected_type:
                        errors.append(f"字段 '{field}' 类型错误，期望 {expected_type}，实际 {actual_type}")
            
            validations = schema.get('validations', [])
            for validation in validations:
                field = validation.get('field')
                rule = validation.get('rule')
                
                if field in data and data[field] is not None:
                    value = data[field]
                    
                    if rule.get('type') == 'min_length':
                        if isinstance(value, (str, list)) and len(value) < rule.get('value', 0):
                            errors.append(f"字段 '{field}' 长度小于最小值 {rule.get('value')}")
                    
                    elif rule.get('type') == 'max_length':
                        if isinstance(value, (str, list)) and len(value) > rule.get('value', 0):
                            errors.append(f"字段 '{field}' 长度大于最大值 {rule.get('value')}")
                    
                    elif rule.get('type') == 'min_value':
                        if isinstance(value, (int, float)) and value < rule.get('value', 0):
                            errors.append(f"字段 '{field}' 值小于最小值 {rule.get('value')}")
                    
                    elif rule.get('type') == 'max_value':
                        if isinstance(value, (int, float)) and value > rule.get('value', 0):
                            errors.append(f"字段 '{field}' 值大于最大值 {rule.get('value')}")
                    
                    elif rule.get('type') == 'pattern':
                        if isinstance(value, str):
                            if not re.match(rule.get('value', ''), value):
                                errors.append(f"字段 '{field}' 不匹配正则模式")
                    
                    elif rule.get('type') == 'in_list':
                        if value not in rule.get('value', []):
                            errors.append(f"字段 '{field}' 不在允许的值列表中")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    def convert_data_type(self, data: Any, type_mapping: Dict[str, str]) -> Any:
        if isinstance(data, dict):
            result = {}
            for k, v in data.items():
                if k in type_mapping and v is not None:
                    target_type = type_mapping[k]
                    try:
                        if target_type == 'int':
                            result[k] = int(v)
                        elif target_type == 'float':
                            result[k] = float(v)
                        elif target_type == 'str':
                            result[k] = str(v)
                        elif target_type == 'bool':
                            if isinstance(v, str):
                                result[k] = v.lower() in ('true', '1', 'yes', 'y')
                            else:
                                result[k] = bool(v)
                        elif target_type == 'datetime':
                            if isinstance(v, str):
                                result[k] = datetime.fromisoformat(v)
                            else:
                                result[k] = v
                        else:
                            result[k] = v
                    except:
                        result[k] = v
                else:
                    result[k] = v
            return result
        elif isinstance(data, list):
            return [self.convert_data_type(item, type_mapping) for item in data]
        return data
