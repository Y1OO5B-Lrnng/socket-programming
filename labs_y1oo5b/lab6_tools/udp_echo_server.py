import socket

HOST, PORT = "127.0.0.1", 9004

def serve() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:    # SOCK_DGRAM = UDP
        s.bind((HOST, PORT))    # listen(), accept() 없음. 연결이라는 개념이 없음 (3-way Handshake 없음)
        s.settimeout(1.0)
        print(f"[UDP 서버] {HOST}:{PORT} 대기 중  Ctrl+C 종료")
        while True:
            try:
                data, addr = s.recvfrom(1024)    # 데이터와 보낸 사람 주소를 같이 받음
            except socket.timeout:    # 1초마다 깨어나 Ctrl+C 확인
                continue
            print(f"[수신] {addr[0]}:{addr[1]} → {data.decode('utf-8', errors='replace')!r}")
            s.sendto(data, addr)    # 보낼 때마다 받는 사람 주소를 지정

if __name__ == "__main__":
    try:
        serve()
    except KeyboardInterrupt:
        print("\n[종료]")
