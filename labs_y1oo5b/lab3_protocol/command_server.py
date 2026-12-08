import socket
from datetime import datetime

from protocol import LineReader, send_line

HOST = "127.0.0.1"
PORT = 9001

class CommandServer:
    COMMANDS = ("HELP", "TIME", "ECHO", "UPPER", "CALC", "QUIT")

    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port

    # ---------------------------------------------------------------
    # 명령 처리 (네트워크와 무관한 순수 함수 → 따로 테스트하기 쉬움)
    # ---------------------------------------------------------------
    def calc(self, expr: str) -> str:    # "3 + 5" → "8". 받은 문자열을 eval()로 실행하면 안 됨
        parts = expr.split()
        if len(parts) != 3:
            raise ValueError("형식: CALC 숫자 연산자 숫자  (예: CALC 3 + 5)")
        a, op, b = float(parts[0]), parts[1], float(parts[2])    # 숫자가 아니면 여기서 ValueError → dispatch에서 ERR로 응답
        if op == "+":
            result = a + b
        elif op == "-":
            result = a - b
        elif op == "*":
            result = a * b
        elif op == "/":
            result = a / b          # b == 0 이면 ZeroDivisionError
        else:
            raise ValueError(f"지원하지 않는 연산자: {op}")
        return str(int(result)) if result == int(result) else str(round(result, 6))    # 정수면 "8", 아니면 "2.5"

    def dispatch(self, line: str) -> str:
        command, _, arg = line.strip().partition(" ")    # "ECHO 안녕" → "ECHO", " ", "안녕"
        command = command.upper()    # help, Help도 같은 명령으로
        if command == "HELP":
            return "OK 사용 가능한 명령: " + ", ".join(self.COMMANDS)
        if command == "TIME":
            return "OK " + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if command == "ECHO":
            return "OK " + arg
        if command == "UPPER":
            return "OK " + arg.upper()
        if command == "CALC":
            try:
                return "OK " + self.calc(arg)
            except ZeroDivisionError:    # calc에서 난 예외를 여기서 잡아 ERR 응답으로 바꿈. 잘못된 식 하나로 서버가 죽지 않게
                return "ERR 0으로 나눌 수 없습니다"
            except ValueError as e:
                return f"ERR {e}"
        if command == "QUIT":
            return "OK BYE"
        return f"ERR 알 수 없는 명령: {command}"

    # ---------------------------------------------------------------
    # 네트워크 부분
    # ---------------------------------------------------------------
    def handle_client(self, conn: socket.socket, addr: tuple) -> None:
        print(f"[접속] {addr[0]}:{addr[1]}")
        with conn:
            reader = LineReader(conn)
            while True:
                line = reader.read_line()
                if line is None:    # 클라이언트가 끊음
                    break
                reply = self.dispatch(line)
                print(f"  {line!r:<24} → {reply!r}")    # 요청을 repr로 24칸 왼쪽 정렬해서 로그를 표처럼
                send_line(conn, reply)
                if reply == "OK BYE":    # QUIT이면 서버가 먼저 끊기
                    break
        print(f"[종료] {addr[0]}:{addr[1]}")

    def serve_forever(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.host, self.port))
            server.listen()
            print(f"[명령어 서버] {self.host}:{self.port} 대기 중  (Ctrl+C 종료)")
            try:
                while True:
                    conn, addr = server.accept()
                    self.handle_client(conn, addr)
            except KeyboardInterrupt:
                print("\n[서버] 종료")

if __name__ == "__main__":
    CommandServer().serve_forever()
