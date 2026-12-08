import socket
import time

from protocol import LineReader, send_line

HOST = "127.0.0.1"
PORT = 9100
LOW_STOCK = 5

class StockServer:
    def __init__(self, host: str = HOST, port: int = PORT):
        self.host = host
        self.port = port
        # {상품코드: [상품명, 수량]}
        self.inventory: dict[str, list] = {
            "A100": ["USB케이블", 30],
            "B200": ["무선마우스", 8],
            "C300": ["모니터암", 0],
        }

    # ---------------------------------------------------------------
    # 업무 로직 (네트워크와 분리 → 단독 테스트 가능)
    # ---------------------------------------------------------------
    def parse_qty(self, text: str) -> int:    # "20" → 20. "0", "-3", "abc", "2.5"는 ValueError
        if not (text.isascii() and text.isdigit()) or int(text) < 1:
            raise ValueError("수량은 1 이상의 정수여야 합니다")   # test_stock.py 기대 문구에 맞춤
        return int(text)

    def warn(self, qty: int) -> str:
        """재고가 LOW_STOCK 이하이면 경고 문구를 돌려줍니다. (완성되어 있음)"""
        return " (재고 부족 경고)" if qty <= LOW_STOCK else ""

    def handle_command(self, line: str) -> str:    # 요청 한 줄 → 응답 한 줄 (STOCK, IN, OUT, LIST, QUIT)
        parts = line.split()
        if not parts:
            return "ERR 빈 요청"
        cmd, args = parts[0].upper(), parts[1:]

        if cmd == "STOCK":
            if len(args) != 1:
                return "ERR 형식: STOCK 상품코드"
            code = args[0].upper()
            if code not in self.inventory:
                return f"ERR 없는 상품: {code}"
            name, qty = self.inventory[code]
            return f"OK {code} {name} {qty}" + self.warn(qty)

        if cmd in ("IN", "OUT"):
            # 검사 순서: ① 인자 개수 → ② 상품 존재 → ③ 수량 형식 → ④ (OUT만) 재고 부족
            if len(args) != 2:
                return f"ERR 형식: {cmd} 상품코드 수량"
            code = args[0].upper()
            if code not in self.inventory:
                return f"ERR 없는 상품: {code}"
            try:
                qty = self.parse_qty(args[1])
            except ValueError as e:
                return f"ERR {e}"
            before = self.inventory[code][1]
            if cmd == "IN":
                after = before + qty
                self.inventory[code][1] = after
                return f"OK {code} {before} -> {after}"
            if qty > before:
                return f"ERR 재고 부족: {code} 현재 {before}, 요청 {qty}"
            after = before - qty
            self.inventory[code][1] = after
            return f"OK {code} {before} -> {after}" + self.warn(after)

        if cmd == "LIST":
            return "OK " + ", ".join(f"{code}={self.inventory[code][1]}" for code in sorted(self.inventory))

        if cmd == "QUIT":
            return "OK BYE"

        return f"ERR 알 수 없는 명령: {cmd}"

    # ---------------------------------------------------------------
    # 네트워크 부분
    # ---------------------------------------------------------------
    def handle_client(self, conn: socket.socket, addr: tuple) -> None:
        print(f"[접속] 단말기 {addr[0]}:{addr[1]}")
        with conn:
            reader = LineReader(conn)
            try:
                while True:
                    line = reader.read_line()
                    if line is None:            # 단말기가 QUIT 없이 끊음 (recv가 b"")
                        break
                    reply = self.handle_command(line)
                    now = time.strftime("%H:%M:%S")
                    print(f"[{now}] {addr[0]}:{addr[1]}  {line!r:<16} →  {reply!r}")
                    send_line(conn, reply)
                    if reply == "OK BYE":
                        break
            except ConnectionError as e:        # 단말기가 강제로 끊김 (RST) → 이 단말기만 끝내고 서버는 계속
                print(f"[끊김] 단말기 {addr[0]}:{addr[1]}  {type(e).__name__}")
        print(f"[종료] 단말기 {addr[0]}:{addr[1]}")

    def serve_forever(self) -> None:    # Echo 서버와 같은 구조. 한 번에 단말기 1대씩 처리
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((self.host, self.port))
            server.listen()
            print(f"[재고 서버] {self.host}:{self.port} 대기 중 (LISTENING)  Ctrl+C 로 종료")
            try:
                while True:
                    conn, addr = server.accept()      # 단말기 올 때까지 여기서 멈춤
                    self.handle_client(conn, addr)    # 1대 끝나야 다음 accept
            except KeyboardInterrupt:
                print("\n[재고 서버] 종료")

if __name__ == "__main__":
    StockServer().serve_forever()
