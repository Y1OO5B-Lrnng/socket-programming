import socket
import threading

HOST = "127.0.0.1"
PORT = 9002
BUFFER_SIZE = 1024
IDLE_TIMEOUT = 60      # 클라이언트가 60초 동안 아무것도 안 보내면 연결 정리

class ThreadedEchoServer:
    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
        self.server_sock: socket.socket | None = None
        self.active = 0                     # 현재 접속 중인 클라이언트 수
        self.lock = threading.Lock()        # 여러 스레드가 self.active 를 동시에 바꾸지 않도록 보호
        self.running = False

    def start(self) -> None:
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen()
        self.server_sock.settimeout(1.0)    # accept()가 1초마다 깨어남. Windows에서 accept() 중 Ctrl+C가 안 먹히는 문제 해결
        self.running = True
        print(f"[서버] {self.host}:{self.port} 대기 중 (멀티 클라이언트)  Ctrl+C 종료")

    def _change_active(self, delta: int) -> int:
        with self.lock:    # 경쟁 조건(race condition) 방지
            self.active += delta
            return self.active

    def handle_client(self, conn: socket.socket, addr: tuple) -> None:    # 스레드 안에서 실행. 한 클라이언트 전담
        name = threading.current_thread().name
        count = self._change_active(+1)
        print(f"[접속] {addr[0]}:{addr[1]}  ({name}, 현재 {count}명)")
        try:
            conn.settimeout(IDLE_TIMEOUT)
            while True:
                data = conn.recv(BUFFER_SIZE)
                if not data:
                    break
                print(f"[{name}] {addr[0]}:{addr[1]} → {data.decode('utf-8', errors='replace')!r}")
                conn.sendall(data)
        except socket.timeout:
            print(f"[{name}] {addr[0]}:{addr[1]} {IDLE_TIMEOUT}초 동안 응답 없음 → 연결 정리")
        except ConnectionResetError:    # 상대가 강제로 끊음 (창을 그냥 닫음 등)
            print(f"[{name}] {addr[0]}:{addr[1]} 상대가 강제로 끊음")
        finally:
            conn.close()
            count = self._change_active(-1)
            print(f"[종료] {addr[0]}:{addr[1]}  (현재 {count}명)")

    def serve_forever(self) -> None:
        self.start()
        try:
            while self.running:
                try:
                    conn, addr = self.server_sock.accept()
                except socket.timeout:    # 1초마다 깨어나 Ctrl+C 확인
                    continue
                t = threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True)    # daemon=True: 메인 프로그램이 끝나면 스레드도 같이 끝남
                t.start()    # 메인 스레드는 바로 다시 accept로 돌아감
        except KeyboardInterrupt:
            print("\n[서버] 종료합니다")
        finally:
            self.running = False
            self.server_sock.close()

if __name__ == "__main__":
    ThreadedEchoServer().serve_forever()
