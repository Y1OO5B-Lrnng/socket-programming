import socket
import time

TIMEOUT = 3.0

# (호스트, 포트, 경로) — 실습용 대상. 회사에서는 실제 사내 서버 주소로 바꿉니다.
TARGETS = [
    ("127.0.0.1", 8080, "/"),                 # 테스트 웹서버 → UP 기대
    ("localhost", 8080, "/no-such-page"),     # 없는 페이지 → WARN(404) 기대
    ("127.0.0.1", 8081, "/"),                 # 아무도 없는 포트 → DOWN(연결 거부) 기대
    ("intranet.invalid", 80, "/"),            # 없는 도메인 → DOWN(DNS 실패) 기대
]

def build_request(host: str, path: str) -> bytes:
    request = (    # 줄바꿈은 \r\n, 마지막 빈 줄(\r\n) 필수
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}\r\n"
        "Connection: close\r\n"
        "\r\n"
    )
    return request.encode("utf-8")

def read_status_line(sock: socket.socket) -> str:
    buffer = b""
    while b"\r\n" not in buffer:    # 전체 응답이 아니라 첫 줄(상태 줄)까지만 받음. LineReader와 같은 원리
        data = sock.recv(1024)
        if not data:
            raise ConnectionError("서버가 응답 없이 연결을 끊음")
        buffer += data
    first_line = buffer.split(b"\r\n", 1)[0]
    return first_line.decode("utf-8", errors="replace")

def parse_status(status_line: str) -> int:
    parts = status_line.split(" ", 2)    # "HTTP/1.1 404 Not Found" → ["HTTP/1.1", "404", "Not Found"]
    if len(parts) < 2 or not parts[0].startswith("HTTP/") or not (parts[1].isdigit() and len(parts[1]) == 3):
        raise ValueError(f"상태 줄 형식이 이상함: {status_line!r}")
    return int(parts[1])

def judge(code: int | None) -> str:
    if code is None:    # 응답 자체를 못 받음 (DNS 실패, 연결 거부, 시간 초과)
        return "DOWN"
    if 200 <= code <= 399:
        return "UP"
    if 400 <= code <= 599:    # 서버는 살아 있지만 페이지 오류
        return "WARN"
    return "WARN"   # 1xx 등 예상 밖 코드

def check(host: str, port: int, path: str = "/") -> dict:
    result = {"target": f"{host}:{port}{path}", "ip": "-", "code": None, "ms": None, "state": "DOWN", "note": ""}
    start = time.perf_counter()
    try:
        ip = socket.gethostbyname(host)    # DNS
        result["ip"] = ip
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(TIMEOUT)
            s.connect((ip, port))    # 3-way Handshake
            s.sendall(build_request(host, path))
            line = read_status_line(s)
        code = parse_status(line)
        result["code"] = code
        result["state"] = judge(code)
        result["note"] = line
    except socket.gaierror:
        result["note"] = "DNS 실패"
    except ConnectionRefusedError:
        result["note"] = "연결 거부 (서버 꺼짐/포트 닫힘)"
    except socket.timeout:
        result["note"] = "시간 초과"
    except (OSError, ValueError) as e:    # gaierror, timeout, ConnectionRefusedError는 모두 OSError의 자식이라 맨 마지막에
        result["note"] = "오류: " + str(e)
    result["ms"] = (time.perf_counter() - start) * 1000
    return result

def print_report(results: list[dict]) -> None:
    """점검 결과 표 출력 (완성되어 있음)"""
    print(f"{'STATE':<6} {'TARGET':<32} {'IP':<15} {'CODE':>4} {'TIME':>8}  NOTE")
    print("-" * 90)
    for r in results:
        code = r["code"] if r["code"] is not None else "-"
        ms = f"{r['ms']:.1f}ms" if r["ms"] is not None else "-"
        print(f"{r['state']:<6} {r['target']:<32} {r['ip']:<15} {code:>4} {ms:>8}  {r['note']}")
    counts = {s: sum(1 for r in results if r["state"] == s) for s in ("UP", "WARN", "DOWN")}
    print("-" * 90)
    print(f"UP {counts['UP']} · WARN {counts['WARN']} · DOWN {counts['DOWN']}  (총 {len(results)}대)")

def main() -> None:
    print(f"=== 아침 헬스체크  {time.strftime('%Y-%m-%d %H:%M')} ===")
    try:
        results = [check(h, p, path) for h, p, path in TARGETS]
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    print_report(results)

if __name__ == "__main__":
    main()
