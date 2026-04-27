from typing import Dict, Any, List
import httpx
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin


def main(params: Dict[str, Any]) -> Dict[str, Any]:
    url = params.get("url")
    action = params.get("action", "fetch")
    
    if not url:
        return {
            "success": False,
            "error": "URL 参数缺失"
        }
    
    try:
        if action == "fetch":
            result = fetch_page(params)
        elif action == "extract_links":
            result = extract_links(params)
        elif action == "extract_text":
            result = extract_text(params)
        elif action == "extract_table":
            result = extract_table(params)
        elif action == "extract_by_pattern":
            result = extract_by_pattern(params)
        else:
            return {
                "success": False,
                "error": f"不支持的操作: {action}"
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


def fetch_page(params: Dict) -> Dict:
    url = params.get("url")
    method = params.get("method", "GET").upper()
    headers = params.get("headers", {})
    params_dict = params.get("params", {})
    json_data = params.get("json")
    timeout = params.get("timeout", 30)
    
    default_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    default_headers.update(headers)
    
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        if method == "GET":
            response = client.get(url, headers=default_headers, params=params_dict)
        elif method == "POST":
            response = client.post(url, headers=default_headers, params=params_dict, json=json_data)
        else:
            raise ValueError(f"不支持的 HTTP 方法: {method}")
        
        response.raise_for_status()
        
        return {
            "url": str(response.url),
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "text": response.text
        }


def extract_links(params: Dict) -> List[str]:
    url = params.get("url")
    html_content = params.get("html")
    filter_pattern = params.get("filter_pattern")
    base_url = params.get("base_url", url)
    
    if html_content:
        soup = BeautifulSoup(html_content, 'lxml')
    else:
        page_data = fetch_page(params)
        soup = BeautifulSoup(page_data["text"], 'lxml')
    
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


def extract_text(params: Dict) -> str:
    url = params.get("url")
    html_content = params.get("html")
    selector = params.get("selector")
    
    if html_content:
        soup = BeautifulSoup(html_content, 'lxml')
    else:
        page_data = fetch_page(params)
        soup = BeautifulSoup(page_data["text"], 'lxml')
    
    if selector:
        elements = soup.select(selector)
        text = ' '.join([elem.get_text(strip=True, separator=' ') for elem in elements])
    else:
        text = soup.get_text(strip=True, separator=' ')
    
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def extract_table(params: Dict) -> List[Dict]:
    url = params.get("url")
    html_content = params.get("html")
    table_selector = params.get("table_selector")
    
    if html_content:
        soup = BeautifulSoup(html_content, 'lxml')
    else:
        page_data = fetch_page(params)
        soup = BeautifulSoup(page_data["text"], 'lxml')
    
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


def extract_by_pattern(params: Dict) -> Dict:
    url = params.get("url")
    html_content = params.get("html")
    patterns = params.get("patterns", {})
    
    if not html_content:
        page_data = fetch_page(params)
        text = page_data["text"]
    else:
        text = html_content
    
    result = {}
    for field_name, pattern in patterns.items():
        matches = re.findall(pattern, text)
        if matches:
            if len(matches) == 1:
                result[field_name] = matches[0]
            else:
                result[field_name] = matches
        else:
            result[field_name] = None
    
    return result
