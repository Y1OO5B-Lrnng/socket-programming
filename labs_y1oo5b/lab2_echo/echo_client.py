import socket
import sys

HOST = "127.0.0.1"
PORT = 9000
BUFFER_SIZE = 1024

class EchoClient:
    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
        self.sock: socket.socket | None = None

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((self.host, self.port))    # connect()가 성공하면 3-way Handshake가 끝난 것
        my_ip, my_port = self.sock.getsockname()    # OS가 자동으로 고른 내 임시 포트
        print(f"[연결] {my_ip}:{my_port}  →  {self.host}:{self.port}  (3-way Handshake 완료)")

    def send_and_receive(self, message: str) -> str:
        self.sock.sendall(message.encode("utf-8"))    # send()는 일부만 보내고 끝날 수 있어서, 다 보낼 때까지 반복해 주는 sendall
        data = self.sock.recv(BUFFER_SIZE)    # 최대 1024바이트. 메시지가 길면 한 번에 다 안 올 수도 있음 (lab3에서 해결)
        return data.decode("utf-8", errors="replace")    # 한글이 바이트 중간에서 잘려 와도 예외 대신 �로 바꿔서 계속 진행

    def close(self) -> None:
        if self.sock:
            self.sock.close()    # 이때 4-way 종료가 시작됨
            self.sock = None    # 닫은 소켓을 다시 안 쓰게. close()가 두 번 불려도 괜찮음
        print("[종료] 연결을 닫았습니다")

def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT   # 예: python echo_client.py 9002
    client = EchoClient(port=port)
    try:
        client.connect()
    except ConnectionRefusedError:
        print("[오류] 서버에 연결할 수 없습니다. echo_server.py 가 실행 중인지 확인하세요.")
        return
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    try:
        while True:
            msg = input("보낼 메시지 (종료: 빈 줄 또는 q) > ").strip()
            if msg in ("", "q"):
                break
            reply = client.send_and_receive(msg)
            print(f"[응답] {reply}")
    except NotImplementedError as e:
        print(f"[미완성] {e}")
    finally:
        client.close()

if __name__ == "__main__":
    main()
