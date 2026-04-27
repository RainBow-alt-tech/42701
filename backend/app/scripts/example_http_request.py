import httpx
from typing import Dict, Any, Optional


def main(params: Dict[str, Any]) -> Dict[str, Any]:
    url = params.get("url")
    method = params.get("method", "GET").upper()
    headers = params.get("headers", {})
    query_params = params.get("params", {})
    json_data = params.get("json")
    timeout = params.get("timeout", 30)
    
    if not url:
        return {
            "success": False,
            "error": "URL 参数缺失"
        }
    
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            if method == "GET":
                response = client.get(url, headers=headers, params=query_params)
            elif method == "POST":
                response = client.post(url, headers=headers, params=query_params, json=json_data)
            elif method == "PUT":
                response = client.put(url, headers=headers, params=query_params, json=json_data)
            elif method == "DELETE":
                response = client.delete(url, headers=headers, params=query_params)
            elif method == "PATCH":
                response = client.patch(url, headers=headers, params=query_params, json=json_data)
            else:
                return {
                    "success": False,
                    "error": f"不支持的 HTTP 方法: {method}"
                }
            
            try:
                result = response.json()
            except:
                result = {"text": response.text}
            
            return {
                "success": True,
                "data": {
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "content": result
                }
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
