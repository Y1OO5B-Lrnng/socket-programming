import socket
import struct

ENCODING = "utf-8"
HEADER = struct.Struct("!I")    # ! = 네트워크 바이트 순서(빅엔디안), I = 4바이트 부호 없는 정수

# ------------------------------------------------------------------
# 방법 1. 줄바꿈(\n) 구분자
# ------------------------------------------------------------------
def send_line(sock: socket.socket, text: str) -> None:
    clean = text.replace("\n", " ")    # text 안의 줄바꿈은 메시지를 쪼개므로 공백으로
    sock.sendall((clean + "\n").encode(ENCODING))    # 끝에 \n을 붙여 메시지 끝을 표시

class LineReader:
    """
    소켓에서 '한 줄씩' 꺼내 주는 도우미.
    recv() 로 받은 조각을 self.buffer 에 쌓아 두고, \\n 이 나올 때마다 한 줄을 잘라 줍니다.
    """

    def __init__(self, sock: socket.socket, bufsize: int = 1024):
        self.sock = sock
        self.bufsize = bufsize
        self.buffer = b""       # 아직 처리하지 않은 bytes 가 쌓이는 곳

    def read_line(self) -> str | None:
        while b"\n" not in self.buffer:
            data = self.sock.recv(self.bufsize)
            if not data:    # 상대가 연결을 끊음
                return None
            self.buffer += data
        line, self.buffer = self.buffer.split(b"\n", 1)    # 첫 \n 기준으로 둘로 자르기. 뒤에 붙어 온 다음 줄 조각은 버퍼에 남겨 둠
        return line.decode(ENCODING, errors="replace").rstrip("\r")    # 상대가 \r\n으로 보내도(telnet 등) 끝의 \r을 떼서 같은 한 줄로

# ------------------------------------------------------------------
# 방법 2. 길이 헤더 (도전 과제)
# ------------------------------------------------------------------
def send_msg(sock: socket.socket, text: str) -> None:
    body = text.encode(ENCODING)
    sock.sendall(HEADER.pack(len(body)) + body)    # [4바이트 길이][본문]

def recv_exact(sock: socket.socket, n: int) -> bytes | None:
    buf = b""
    while len(buf) < n:    # 정확히 n바이트를 채울 때까지 recv 반복
        chunk = sock.recv(n - len(buf))
        if not chunk:    # 중간에 끊김
            return None
        buf += chunk
    return buf

def recv_msg(sock: socket.socket) -> str | None:
    header = recv_exact(sock, HEADER.size)    # 헤더 4바이트로 본문 길이를 먼저 알아냄
    if header is None:
        return None
    (length,) = HEADER.unpack(header)    # unpack은 값이 하나여도 튜플로 돌려줘서 (length,)로 꺼냄
    body = recv_exact(sock, length)
    if body is None:
        return None
    return body.decode(ENCODING, errors="replace")
