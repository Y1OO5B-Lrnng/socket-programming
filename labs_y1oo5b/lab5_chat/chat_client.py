import socket
import sys
import threading

from protocol import LineReader, send_line

PORT = 9003

class ChatClient:
    def __init__(self, host: str, port: int = PORT):
        self.host = host
        self.port = port
        self.sock: socket.socket | None = None
        self.connected = threading.Event()     # 연결 상태 플래그 (스레드끼리 공유)

    def connect(self) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=5)
        self.sock.settimeout(None)    # 받기 스레드는 무한 대기해야 하므로
        self.connected.set()    # 연결됨 표시. 두 스레드가 이걸 보고 반복을 이어 감

    def receive_loop(self) -> None:    # 수신 스레드: 서버가 보낸 줄을 계속 받아 출력
        reader = LineReader(self.sock)
        try:
            while self.connected.is_set():
                line = reader.read_line()
                if line is None:
                    print("\r[서버와 연결이 끊겼습니다] Enter 를 누르면 종료합니다")    # 메인 스레드는 input()에 멈춰 있어서 Enter를 쳐야 반복을 빠져나감
                    break
                print(f"\r{line}\n> ", end="", flush=True)    # 입력 중인 프롬프트를 다시 그려 주기
        except OSError:    # 내가 소켓을 닫았을 때 발생하므로 조용히 종료
            pass
        finally:
            self.connected.clear()

    def run(self) -> None:
        threading.Thread(target=self.receive_loop, daemon=True).start()    # 받기는 수신 스레드, 보내기는 메인 스레드(input)
        try:
            while self.connected.is_set():
                text = input("> ")
                if not self.connected.is_set():    # 입력하는 사이 서버가 끊었으면 보내지 않고 끝냄
                    break
                send_line(self.sock, text)
                if text.strip() == "/quit":
                    break
        except (KeyboardInterrupt, EOFError):    # Ctrl+C, Ctrl+Z(입력 끝)도 조용히 종료
            pass
        finally:
            self.connected.clear()
            self.sock.close()    # 닫으면 받기 스레드의 recv가 OSError로 깨어나 끝남

def main() -> None:
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    client = ChatClient(host)
    try:
        client.connect()
    except (ConnectionRefusedError, socket.timeout, OSError) as e:
        print(f"[오류] {host}:{PORT} 에 연결할 수 없습니다 ({e}).")
        print("  서버 실행 여부, IP 주소, 방화벽(개인 네트워크 허용)을 확인하세요.")
        return
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    print(f"[연결] {host}:{PORT}  (/quit 으로 종료)")
    try:
        client.run()
    except NotImplementedError as e:
        print(f"[미완성] {e}")
    print("[종료]")

if __name__ == "__main__":
    main()
