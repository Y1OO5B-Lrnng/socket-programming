import platform
import socket
import subprocess
from datetime import datetime

from port_checker import check_port

TARGETS = [    # 점검 대상은 환경에 맞게 수정
    {"name": "공유기(게이트웨이)", "host": "192.168.0.1", "ports": [80]},
    {"name": "구글 DNS",          "host": "8.8.8.8",     "ports": [53, 443]},
    {"name": "구글",              "host": "google.com",  "ports": [80, 443]},
    {"name": "내 PC 실습 서버",    "host": "127.0.0.1",   "ports": [9002, 9003]},
]

def resolve(host: str) -> str | None:    # ① DNS (응용 계층): 도메인 → IP 변환이 되는가
    try:
        return socket.gethostbyname(host)    # 이미 IP면 그대로 돌려줌
    except socket.gaierror:
        return None

def ping(host: str, timeout_sec: int = 1) -> bool:    # ② PING (네트워크 계층): ICMP 응답이 오는가
    if platform.system() == "Windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout_sec * 1000), host]
    else:
        cmd = ["ping", "-c", "1", "-W", str(timeout_sec), host]
    try:
        return subprocess.run(cmd, capture_output=True).returncode == 0
    except FileNotFoundError:    # ping 명령이 없는 환경
        return False

def check_target(target: dict) -> dict:    # ③ PORT (전송 계층)까지 점검하고 아래 계층부터 진단
    ip = resolve(target["host"])
    result = {"name": target["name"], "host": target["host"], "ip": ip,
              "ping": False, "ports": {}, "diagnosis": ""}
    if ip is None:
        result["diagnosis"] = "DNS 실패: 도메인 또는 DNS 설정 확인"
        return result
    result["ping"] = ping(ip)
    result["ports"] = {p: check_port(ip, p) for p in target["ports"]}
    not_open = [p for p, s in result["ports"].items() if s != "OPEN"]
    if not result["ping"]:
        if len(not_open) == len(result["ports"]):
            result["diagnosis"] = "응답 없음: 장비 꺼짐 / 경로 / 방화벽 확인"
        else:
            result["diagnosis"] = "ICMP 차단(서비스는 정상)"
    elif not_open:    # PING은 되는데 포트가 안 됨 → 서버는 살아 있고 서비스(프로세스)나 방화벽 문제
        result["diagnosis"] = f"서버는 살아 있음, 포트 {', '.join(map(str, not_open))} 서비스 확인"
    else:
        result["diagnosis"] = "정상"
    return result

def main() -> None:
    print(f"=== 아침 네트워크 점검  {datetime.now():%Y-%m-%d %H:%M} ===")
    try:
        results = [check_target(t) for t in TARGETS]
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    for r in results:
        ports = " ".join(f"{p}:{s}" for p, s in r["ports"].items()) or "-"
        mark = "OK " if r["diagnosis"] == "정상" else "!! "
        print(f"{mark}{r['name']:<14} {r['host']:<14} ip={r['ip'] or '-':<15} "
              f"ping={'O' if r['ping'] else 'X'}  {ports}")
        print(f"     └ {r['diagnosis']}")

if __name__ == "__main__":
    main()
