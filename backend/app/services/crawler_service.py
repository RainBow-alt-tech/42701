from typing import Optional, Dict, Any, List, Union
from datetime import datetime
import httpx
from bs4 import BeautifulSoup
import re
import json
from urllib.parse import urljoin, urlparse


class CrawlerService:
    def __init__(self):
        self.session: Optional[httpx.AsyncClient] = None
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
    
    async def __aenter__(self):
        self.session = httpx.AsyncClient(headers=self.headers, follow_redirects=True)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()
    
    async def fetch_url(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        timeout: int = 30
    ) -> httpx.Response:
        if not self.session:
            async with httpx.AsyncClient(headers=self.headers, follow_redirects=True) as client:
                return await self._make_request(
                    client, url, method, headers, params, json_data, data, timeout
                )
        
        return await self._make_request(
            self.session, url, method, headers, params, json_data, data, timeout
        )
    
    async def _make_request(
        self,
        client: httpx.AsyncClient,
        url: str,
        method: str,
        headers: Optional[Dict[str, str]],
        params: Optional[Dict[str, Any]],
        json_data: Optional[Dict[str, Any]],
        data: Optional[Dict[str, Any]],
        timeout: int
    ) -> httpx.Response:
        request_headers = {**self.headers}
        if headers:
            request_headers.update(headers)
        
        method = method.upper()
        
        if method == "GET":
            response = await client.get(url, headers=request_headers, params=params, timeout=timeout)
        elif method == "POST":
            response = await client.post(
                url, headers=request_headers, params=params, json=json_data, data=data, timeout=timeout
            )
        elif method == "PUT":
            response = await client.put(
                url, headers=request_headers, params=params, json=json_data, data=data, timeout=timeout
            )
        elif method == "DELETE":
            response = await client.delete(url, headers=request_headers, params=params, timeout=timeout)
        elif method == "PATCH":
            response = await client.patch(
                url, headers=request_headers, params=params, json=json_data, data=data, timeout=timeout
            )
        else:
            raise ValueError(f"不支持的 HTTP 方法: {method}")
        
        response.raise_for_status()
        return response
    
    async def fetch_html(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        timeout: int = 30
    ) -> BeautifulSoup:
        response = await self.fetch_url(url, method, headers, params, timeout=timeout)
        html = response.text
        
        return BeautifulSoup(html, 'lxml')
    
    async def fetch_json(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        timeout: int = 30
    ) -> Dict[str, Any]:
        json_headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if headers:
            json_headers.update(headers)
        
        response = await self.fetch_url(
            url, method, json_headers, params, json_data, timeout=timeout
        )
        
        return response.json()
    
    def extract_links(
        self,
        soup: BeautifulSoup,
        base_url: Optional[str] = None,
        filter_pattern: Optional[str] = None
    ) -> List[str]:
        links = []
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            
            if base_url:
                href = urljoin(base_url, href)
            
            if filter_pattern:
                if not re.search(filter_pattern, href):
                    continue
            
            links.append(href)
        
        return list(set(links))
    
    def extract_text(
        self,
        soup: BeautifulSoup,
        selector: Optional[str] = None
    ) -> str:
        if selector:
            elements = soup.select(selector)
            text = ' '.join([elem.get_text(strip=True, separator=' ') for elem in elements])
        else:
            text = soup.get_text(strip=True, separator=' ')
        
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def extract_table(
        self,
        soup: BeautifulSoup,
        table_selector: Optional[str] = None
    ) -> List[Dict[str, str]]:
        tables = soup.select(table_selector) if table_selector else soup.find_all('table')
        all_rows = []
        
        for table in tables:
            headers = []
            header_row = table.find('tr')
            if header_row:
                headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
            
            for row in table.find_all('tr')[1:]:
                cells = [td.get_text(strip=True) for td in row.find_all(['td', 'th'])]
                
                row_data = {}
                for i, cell in enumerate(cells):
                    if i < len(headers) and headers[i]:
                        row_data[headers[i]] = cell
                    else:
                        row_data[f"column_{i}"] = cell
                
                if row_data:
                    all_rows.append(row_data)
        
        return all_rows
    
    def extract_by_pattern(
        self,
        text: str,
        pattern: str
    ) -> List[str]:
        matches = re.findall(pattern, text)
        return matches
    
    async def fetch_api_data(
        self,
        api_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        url = api_config.get('url')
        method = api_config.get('method', 'GET')
        headers = api_config.get('headers', {})
        params = api_config.get('params', {})
        json_data = api_config.get('json_data')
        auth_config = api_config.get('auth')
        
        if auth_config:
            auth_type = auth_config.get('type')
            if auth_type == 'bearer':
                headers['Authorization'] = f"Bearer {auth_config.get('token')}"
            elif auth_type == 'basic':
                import base64
                credentials = f"{auth_config.get('username')}:{auth_config.get('password')}"
                headers['Authorization'] = f"Basic {base64.b64encode(credentials.encode()).decode()}"
            elif auth_type == 'api_key':
                key_name = auth_config.get('key_name', 'api_key')
                key_value = auth_config.get('key_value')
                if auth_config.get('in_header', True):
                    headers[key_name] = key_value
                else:
                    params[key_name] = key_value
        
        try:
            if api_config.get('response_type') == 'json':
                data = await self.fetch_json(url, method, headers, params, json_data)
            else:
                response = await self.fetch_url(url, method, headers, params, json_data)
                data = {
                    'text': response.text,
                    'status_code': response.status_code,
                    'headers': dict(response.headers)
                }
            
            return {"success": True, "data": data}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
