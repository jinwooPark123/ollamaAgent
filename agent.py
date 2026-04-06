import ollama
from tools import TOOL_FUNCTIONS

class Agent:
    def __init__(self, model_name="qwen2.5-coder:7b"):
        self.model_name = model_name
        self.messages = [
            {"role": "system", "content": "You are a helpful AI assistant with access to tools. If you need to search information, use 'search_wikipedia'. If you need to save, create, or append to files, use 'modify_file' and specify the mode. To read a file, use 'read_file'. Always use tools instead of hallucinating facts. After using a tool, provide a concise answer based on the tool's result."}
        ]
        
        # Ollama API에 전달할 Tool 스키마 정의 (OpenAI 형식 호환)
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Reads the content of a local file.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filepath": {"type": "string", "description": "The path to the file to read (e.g. 'result.txt')."}
                        },
                        "required": ["filepath"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "modify_file",
                    "description": "Writes or appends text to a local file.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filepath": {"type": "string", "description": "The path to the file to modify."},
                            "content": {"type": "string", "description": "The string content to write or append."},
                            "mode": {
                                "type": "string", 
                                "description": "Use 'overwrite' to replace existing content completely, or 'append' to add to the end of the file.",
                                "enum": ["overwrite", "append"]
                            }
                        },
                        "required": ["filepath", "content", "mode"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "search_wikipedia",
                    "description": "Searches Wikipedia with a keyword and returns the article's text summary. Use this to find information about any topic, person, or concept.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "keyword": {"type": "string", "description": "The keyword to search on Wikipedia (e.g., 'Python')."}
                        },
                        "required": ["keyword"]
                    }
                }
            }
        ]

    def chat_step(self, user_input: str):
        """
        사용자 입력을 받아 Multi-step Tool Calling을 수행하는 함수.
        """
        self.messages.append({"role": "user", "content": user_input})
        
        while True:
            # 1. LLM에게 메시지 및 사용 가능한 Tools 전달
            response = ollama.chat(
                model=self.model_name,
                messages=self.messages,
                tools=self.tools
            )
            
            message = response["message"]
            self.messages.append(message)
            
            # 2. Tool 호출 여부 확인
            tool_calls = message.get("tool_calls") or []
            content_str = message.get("content", "") or ""
            
            # [핵심 로직!] Ollama 버전 또는 모델 구문분석 한계로 인해, 
            # tool_calls 배열이 비어있고 일반 텍스트(content) 내부에 JSON 텍스트로 응답한 경우를 수동 파싱합니다.
            if not tool_calls and '"name"' in content_str and '"arguments"' in content_str:
                import json
                
                # [강력한 보완] 정규식의 한계(내부에 중괄호가 포함된 문자열 등)를 극복하기 위한
                # 완벽한 괄호 카운팅(Bracket-counting) 기반 JSON 추출기
                bracket_level = 0
                current_json = ""
                in_string = False
                escape_char = False
                
                for char in content_str:
                    if char == '"' and not escape_char:
                        in_string = not in_string
                    elif char == '\\' and not escape_char:
                        escape_char = True
                        current_json += char
                        continue
                        
                    escape_char = False
                    
                    # 문자열 내부가 아닐 때만 괄호 레벨을 추적합니다.
                    if not in_string:
                        if char == '{':
                            bracket_level += 1
                        elif char == '}':
                            bracket_level -= 1
                            
                    # 첫 번째 괄호가 시작된 이후부터 문자열을 수집합니다.
                    if bracket_level > 0 or (bracket_level == 0 and char == '}'):
                        current_json += char
                        # 최상단 괄호가 온전히 닫히면 JSON으로 파싱을 시도합니다.
                        if bracket_level == 0:
                            try:
                                parsed = json.loads(current_json)
                                if "name" in parsed and "arguments" in parsed:
                                    tool_calls.append({"function": parsed})
                            except Exception:
                                pass
                            current_json = ""
                
                # [에이전트 체이닝(Chaining) 오류 보정]
                # 스크린샷에서 보신 것처럼, LLM은 검색 결과도 안 나왔는데 미리 modify_file을 호출하며 
                # 내용을 "<검색한 결과를 여기에 요약합니다>"라고 퉁쳐버리는 지름길(환각)을 선택했습니다.
                # 에이전트가 결과를 보고 판단하도록 강제하기 위해 한 번 루프에 오직 한 개의 도구만 부르도록 통제합니다!
                if len(tool_calls) > 1:
                    print("\n[!] 에이전트가 두 개 이상의 도구를 동시에 부르려 했습니다. (검색을 안하고 저장부터 하려는 시도 방지)")
                    print("[!] 강제로 첫 번째 도구만 실행하고, 결과를 확인한 뒤 다음 판단을 내리도록 유도합니다.")
                    tool_calls = [tool_calls[0]]
            
            if not tool_calls:
                # Tool 호출이 없으면 최종 답변으로 간주하고 루프 종료
                return content_str
            
            # 3. Tool 호출이 있다면 실행
            print(f"\n[Agent가 Tool을 사용합니다]")
            for tool_call in tool_calls:
                function_name = tool_call["function"]["name"]
                args = tool_call["function"].get("arguments", {})
                
                print(f" -> 실행 도구: {function_name}")
                print(f" -> 파라미터: {args}")
                
                # 도구 실행
                if function_name in TOOL_FUNCTIONS:
                    tool_func = TOOL_FUNCTIONS[function_name]
                    try:
                        result = tool_func(**args)
                    except Exception as e:
                        result = f"Error executing {function_name}: {e}"
                else:
                    result = f"Error: Tool '{function_name}' not found."
                    
                print(f" -> 도구 실행 완료 (결과 길이: {len(str(result))}자)")
                
                # 실행 결과를 역할 'user' (구버전 호환)를 통해 메시지에 추가
                self.messages.append({
                    "role": "user",
                    "content": f"[도구 '{function_name}' 실행 결과]\n{str(result)}\n\n위 결과를 바탕으로 다음 행동을 진행하거나 최종 답변을 한국어로 정리해주세요.",
                })
            
            # 결과를 바탕으로 다시 응답을 받기 위해 루프를 계속 진행! (Multi-step)
