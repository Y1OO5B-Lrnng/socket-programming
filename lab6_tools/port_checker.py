import errno
import socket
import sys
from concurrent.futures import ThreadPoolExecutor

WELL_KNOWN = {
    20: "FTP-DATA", 21: "FTP", 22: "SSH", 23: "TELNET", 25: "SMTP", 53: "DNS",
    80: "HTTP", 443: "HTTPS", 445: "SMB", 3306: "MySQL", 3389: "RDP",
    9000: "LAB2", 9001: "LAB3", 9002: "LAB4", 9003: "LAB5",
}
DEFAULT_PORTS = [22, 80, 443, 445, 3389, 9000, 9001, 9002, 9003]

def check_port(host: str, port: int, timeout: float = 1.0) -> str:    # 내 PC나 점검 허가를 받은 서버에만 사용
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            code = s.connect_ex((host, port))    # connect()와 달리 실패해도 예외 대신 오류 번호를 돌려줌
    except socket.timeout:
        return "FILTERED"
    if code == 0:    # 연결 성공: 그 포트에 LISTENING 하는 프로그램이 있음
        return "OPEN"
    if code in (errno.EAGAIN, errno.EWOULDBLOCK, errno.ETIMEDOUT, 10035, 10060, 11):    # 시간 초과: 방화벽이 패킷을 버리고 있을 가능성. Windows는 예외 대신 10035 같은 코드를 줌
        return "FILTERED"
    return "CLOSED"    # 즉시 거절(RST): 서버는 살아 있지만 그 포트를 쓰는 프로그램 없음

def check_ports(host: str, ports: list[int], timeout: float = 1.0) -> dict[int, str]:
    with ThreadPoolExecutor(max_workers=50) as pool:    # 순서대로 하면 FILTERED 포트마다 timeout초씩 기다려 느림
        states = pool.map(lambda p: check_port(host, p, timeout), ports)
    return dict(zip(ports, states))

def parse_ports(args: list[str]) -> list[int]:
    """"22", "80", "9000-9003" 같은 인자를 정수 포트 리스트로 바꿉니다. (완성되어 있음)"""
    ports: list[int] = []
    for a in args:
        if "-" in a:
            lo, hi = map(int, a.split("-"))
            ports.extend(range(lo, hi + 1))
        else:
            ports.append(int(a))
    return sorted(set(p for p in ports if 0 < p < 65536))

def print_report(host: str, results: dict[int, str]) -> None:
    icons = {"OPEN": "●", "CLOSED": "○", "FILTERED": "◌"}
    print(f"\n점검 대상: {host}")
    print(f"{'PORT':>6}  {'SERVICE':<10} STATE")
    print("-" * 32)
    for port, state in sorted(results.items()):
        print(f"{port:>6}  {WELL_KNOWN.get(port, '-'):<10} {icons[state]} {state}")
    open_ports = [p for p, s in results.items() if s == "OPEN"]
    print(f"\n열린 포트 {len(open_ports)}개: {open_ports}")
    print("→ 쓰지 않는 서비스가 OPEN 이면 보안 점검 대상입니다. (netstat -ano 로 PID 확인)")

def main() -> None:
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    ports = parse_ports(sys.argv[2:]) or DEFAULT_PORTS
    try:
        results = check_ports(host, ports)
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    print_report(host, results)

if __name__ == "__main__":
    main()
