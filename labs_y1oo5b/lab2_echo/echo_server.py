import socket

HOST = "127.0.0.1"   # 내 컴퓨터 안에서만 접속 허용. 다른 PC에서 접속하려면 "0.0.0.0"
PORT = 9000          # 1024 이상, 다른 프로그램이 쓰지 않는 번호
BUFFER_SIZE = 1024

class EchoServer:
    """받은 메시지를 그대로 돌려주는 TCP 서버"""

    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
        self.server_sock: socket.socket | None = None

    def start(self) -> None:
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)    # 서버를 껐다 바로 켜도 "포트 사용 중" 오류가 안 나게
        self.server_sock.bind((self.host, self.port))    # 이 IP:포트를 내가 쓰겠다고 OS에 등록
        self.server_sock.listen()    # 접속 대기(LISTENING) 시작
        print(f"[서버] {self.host}:{self.port} 에서 대기 중 (LISTENING)  Ctrl+C 로 종료")

    def handle_client(self, conn: socket.socket, addr: tuple) -> None:
        with conn:    # 대화가 끝나면 conn 자동 close
            while True:
                data = conn.recv(BUFFER_SIZE)
                if not data:    # b''이면 클라이언트가 연결을 끊은 것
                    break
                print(f"[수신] {addr[0]}:{addr[1]} → {data.decode('utf-8', errors='replace')!r}")    # !r은 repr로 출력해서 따옴표, 공백, 줄바꿈(\n)까지 보임
                conn.sendall(data)    # 받은 bytes를 그대로 돌려줌 (echo)
        print(f"[종료] {addr[0]}:{addr[1]} 연결 끊김")

    def serve_forever(self) -> None:
        self.start()
        try:
            while True:
                conn, addr = self.server_sock.accept()    # 손님이 올 때까지 멈춤(blocking). 손님마다 새 소켓 conn을 돌려줌
                print(f"[접속] {addr[0]}:{addr[1]}  (새 소켓으로 대화 시작)")
                self.handle_client(conn, addr)    # 한 손님이 끝나야 다음 accept (한 번에 한 명)
        except KeyboardInterrupt:
            print("\n[서버] 종료합니다")
        finally:
            if self.server_sock:    # start()에서 실패하면 소켓이 없을 수도 있어서 확인
                self.server_sock.close()    # Ctrl+C로 끝나도 포트를 놓아 줌

if __name__ == "__main__":
    EchoServer().serve_forever()
