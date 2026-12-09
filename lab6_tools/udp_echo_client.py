import socket

HOST, PORT = "127.0.0.1", 9004

def send_and_wait(message: str, timeout: float = 1.0, retries: int = 3) -> str | None:    # 응답이 없으면 retries번까지 다시 보냄
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)    # UDP는 받았는지 확인하지 않아서 timeout과 재시도를 직접 만들어야 함
        for attempt in range(1, retries + 1):
            s.sendto(message.encode("utf-8"), (HOST, PORT))    # 서버가 꺼져 있어도 성공함
            try:
                data, _ = s.recvfrom(1024)
                return data.decode("utf-8", errors="replace")
            except socket.timeout:
                print(f"  {attempt}번째 응답 없음, 재전송...")
            except ConnectionResetError:    # Windows: 서버가 없으면 이 예외가 날 수 있음
                print(f"  {attempt}번째: 서버 포트가 닫혀 있음, 재전송...")
    return None

def main() -> None:
    while True:
        msg = input("UDP로 보낼 메시지 (종료: 빈 줄) > ").strip()
        if not msg:
            break
        try:
            reply = send_and_wait(msg)
        except NotImplementedError as e:
            print(f"[미완성] {e}")
            return
        print(f"[응답] {reply}" if reply is not None else "[실패] 응답을 받지 못했습니다 (UDP는 보장하지 않음)")

if __name__ == "__main__":
    main()
