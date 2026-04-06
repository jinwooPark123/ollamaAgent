import os
import requests
from bs4 import BeautifulSoup

def read_file(filepath: str) -> str:
    """Reads the content of a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error reading file {filepath}: {str(e)}"

def modify_file(filepath: str, content: str, mode: str = 'overwrite') -> str:
    """Writes or appends content to a file."""
    try:
        file_mode = 'a' if mode == 'append' else 'w'
        with open(filepath, file_mode, encoding='utf-8') as f:
            f.write(content)
        return f"Successfully modified file {filepath} ({mode} mode)."
    except Exception as e:
        return f"Error modifying file {filepath}: {str(e)}"

def search_wikipedia(keyword: str) -> str:
    """Searches Wikipedia for a given keyword and returns a summary of the text."""
    url = "https://ko.wikipedia.org/w/api.php"
    
    # 위키미디어 재단은 봇 접속 시 차단을 방지하기 위해 신원이 확실한 User-Agent를 요구합니다.
    # 일반 브라우저(Mozilla/5.0)로 위장하면 오히려 스크래퍼로 간주되어 403 차단 및 JSON 파싱 에러(68자)가 발생합니다.
    headers = {
        'User-Agent': 'LocalAIAgentStudy/1.0 (https://github.com/example; contact@example.com) python-requests'
    }
    
    # 1. Opensearch를 이용해 키워드와 가장 관련 있는 공식 문서 제목(Title)을 찾습니다.
    # (예: '젤다' -> '젤다의 전설 시리즈' 등 동음이의어를 피하기 위함)
    search_params = {
        "action": "opensearch",
        "search": keyword,
        "limit": 1,
        "format": "json"
    }
    
    try:
        search_res = requests.get(url, params=search_params, headers=headers)
        if search_res.status_code != 200:
            return f"Error: Opensearch failed with status code {search_res.status_code}. Response: {search_res.text[:100]}"
            
        try:
            search_data = search_res.json()
        except ValueError:
            return f"Error: Opensearch JSON parsing failed. Body: {search_res.text[:100]}"
        
        if len(search_data) < 2 or not search_data[1]:
            return f"Wikipedia page for '{keyword}' not found."
            
        exact_title = search_data[1][0] # 가장 연관성 높은 첫 번째 문서 제목
        
        # 2. 찾은 정확한 제목으로 본문 요약을 요청합니다.
        extract_params = {
            "action": "query",
            "prop": "extracts",
            "exsentences": 10,
            "explaintext": 1,
            "titles": exact_title,
            "format": "json"
        }
        
        response = requests.get(url, params=extract_params, headers=headers)
        if response.status_code != 200:
            return f"Error: Request failed with status code {response.status_code}. Response: {response.text[:100]}"
            
        try:
            data = response.json()
        except ValueError:
            return f"Error: Failed to parse JSON. Server returned 200 but body is: {response.text[:100]}"
            
        pages = data.get("query", {}).get("pages", {})
        
        for page_id in pages:
            summary = pages[page_id].get("extract", "").strip()
            if not summary:
                return f"The page for '{exact_title}' exists but has no text."
                
            return f"--- Search result for '{exact_title}' ---\n{summary}"
        
        return "No results found."
    except Exception as e:
        import traceback
        return f"Error searching Wikipedia: {str(e)}\n{traceback.format_exc()}"

# 실행 가능한 도구 함수들을 매핑해둡니다.
TOOL_FUNCTIONS = {
    "read_file": read_file,
    "modify_file": modify_file,
    "search_wikipedia": search_wikipedia
}
