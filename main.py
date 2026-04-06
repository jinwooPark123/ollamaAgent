from agent import Agent

def print_welcome_message():
    print("="*60)
    print("🤖 Local AI Agent (Ollama) REPL (Read-Eval-Print Loop)")
    print(" 지원 도구: 위키백과 검색(search_wikipedia), 파일 읽기/쓰기/추가")
    print(" Multi-step Tool Calling 데모 프로그램입니다.")
    print(" 종료하려면 'exit' 또는 'quit'를 입력하세요.")
    print("="*60)

def main():
    print_welcome_message()
    
    # 에이전트 인스턴스 생성 (qwen2.5-coder:7b 사용)
    agent = Agent(model_name="qwen2.5-coder:7b")
    
    while True:
        try:
            user_input = input("\n👤 유저: ")
            
            if user_input.strip().lower() in ["exit", "quit"]:
                print("프로그램을 종료합니다.")
                break
                
            if not user_input.strip():
                continue
                
            print("\n🤖 처리 중...")
            
            # 에이전트에게 메시지 전달 및 응답 대기 (내부적으로 여러 Tool이 호출될 수 있음)
            reply = agent.chat_step(user_input)
            
            print(f"\n🤖 에이전트: {reply}")
            
        except KeyboardInterrupt:
            print("\n프로그램을 종료합니다.")
            break
        except Exception as e:
            print(f"\n[오류 발생] {e}")

if __name__ == "__main__":
    main()
