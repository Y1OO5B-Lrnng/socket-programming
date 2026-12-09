import socket
import threading

from protocol import LineReader, send_line

HOST = "0.0.0.0"      # ★ 모든 랜카드에서 접속 허용 (다른 PC에서 들어올 수 있게)
PORT = 9003

def get_local_ip() -> str:
    """학생들에게 알려 줄 강사 PC의 사설 IP (LAB 1 워밍업과 같은 방법)"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"

class ChatServer:
    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
        self.clients: dict[socket.socket, str] = {}   # {연결 소켓: 닉네임}
        self.lock = threading.Lock()                    # self.clients 보호용

    # ---------------------------------------------------------------
    def broadcast(self, text: str, exclude: socket.socket | None = None) -> None:    # 접속한 모두에게 한 줄 보내기 (exclude는 제외)
        print(text)
        with self.lock:
            targets = list(self.clients)    # 복사본을 만들어 lock을 오래 잡지 않기
        for conn in targets:
            if conn is exclude:
                continue
            try:
                send_line(conn, text)
            except OSError:
                self.remove(conn)    # 이미 끊긴 클라이언트 정리

    def remove(self, conn: socket.socket) -> str | None:
        with self.lock:
            return self.clients.pop(conn, None)    # 없으면 None. broadcast와 finally 양쪽에서 불려도 에러 안 남

    def register(self, conn: socket.socket, nickname: str) -> bool:
        with self.lock:    # 확인과 등록을 lock 안에서 한 번에 (사이에 다른 스레드가 끼면 같은 닉네임이 둘 생김)
            if nickname in self.clients.values():
                return False
            self.clients[conn] = nickname
            return True

    def nicknames(self) -> list[str]:
        with self.lock:
            return sorted(self.clients.values())

    # ---------------------------------------------------------------
    def handle_client(self, conn: socket.socket, addr: tuple) -> None:    # 스레드에서 실행. 한 사람의 채팅을 처리
        reader = LineReader(conn)
        try:
            nickname = None
            while nickname is None:    # 닉네임 받기. 비었거나 중복이면 다시 묻기
                send_line(conn, "NICK? 닉네임을 입력하세요")
                name = reader.read_line()
                if name is None:    # 닉네임 입력 전에 끊음. finally에서 정리됨
                    return
                name = name.strip()[:20]    # 앞뒤 공백 빼고 20자까지만
                if not name or name.startswith("/"):    # /로 시작하면 /list 같은 명령과 헷갈려서 막음
                    send_line(conn, "ERR 닉네임은 비울 수 없고 / 로 시작할 수 없습니다")
                elif not self.register(conn, name):
                    send_line(conn, f"ERR '{name}' 은(는) 이미 사용 중인 닉네임입니다")
                else:
                    nickname = name
            send_line(conn, f"OK {nickname} 님 환영합니다. /list 접속자 목록, /quit 퇴장")
            self.broadcast(f"*** {nickname} 님이 입장했습니다 ({addr[0]})")

            while True:    # 대화 루프
                line = reader.read_line()
                if line is None or line.strip() == "/quit":
                    break
                if line.strip() == "/list":
                    send_line(conn, "접속자: " + ", ".join(self.nicknames()))
                elif line.strip():    # 빈 줄은 안 뿌림
                    self.broadcast(f"[{nickname}] {line}")
        except (ConnectionResetError, OSError):    # 창 닫기 같은 강제 종료(RST). 이 손님만 끝내고 서버는 계속
            pass
        finally:
            left = self.remove(conn)    # 닉네임이 있었으면 퇴장 알림
            conn.close()
            if left:    # 닉네임 등록 전에 나간 손님은 알림 안 보냄
                self.broadcast(f"*** {left} 님이 퇴장했습니다")

    def serve_forever(self) -> None:
        """서버 시작 (완성되어 있음 - LAB 4 와 같은 구조)"""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.host, self.port))
            server.listen()
            server.settimeout(1.0)    # accept()가 1초마다 깨어나 Ctrl+C 확인 (Windows는 accept() 중 Ctrl+C가 안 먹힘)
            print(f"[채팅 서버] 포트 {self.port} 대기 중")
            print(f"  학생 접속 명령:  python chat_client.py {get_local_ip()}")
            try:
                while True:
                    try:
                        conn, addr = server.accept()
                    except socket.timeout:
                        continue
                    threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()    # 손님마다 스레드 하나. 메인 스레드는 바로 다시 accept
            except KeyboardInterrupt:
                print("\n[서버] 종료")

if __name__ == "__main__":
    ChatServer().serve_forever()
