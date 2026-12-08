import socket
import sys

HTTP_PORT = 80          # HTTP 기본 포트 (HTTPS는 443이지만 암호화가 필요하므로 이번 실습은 80)
BUFFER_SIZE = 4096      # recv() 한 번에 받을 최대 바이트 수

def resolve(host: str) -> str:
    return socket.gethostbyname(host)    # DNS 조회: 도메인 → IP

def build_http_request(host: str, path: str = "/") -> bytes:
    request = (    # 줄바꿈은 \r\n, 헤더 끝은 빈 줄(\r\n\r\n)
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}\r\n"
        "User-Agent: python-socket-lab/1.0\r\n"
        "Connection: close\r\n"    # 응답 후 서버가 연결을 끊도록 요청
        "\r\n"
    )
    return request.encode("utf-8")    # 네트워크로는 str이 아니라 bytes만 보낼 수 있음

def show_socket_info(sock: socket.socket) -> None:
    """
    연결된 소켓의 '내 주소:포트' 와 '상대 주소:포트' 를 출력합니다.
    이 값은 다른 터미널에서 `netstat -an` 으로 본 ESTABLISHED 줄과 같습니다.
    (이 함수는 완성되어 있습니다)
    """
    local_ip, local_port = sock.getsockname()
    remote_ip, remote_port = sock.getpeername()
    print(f"    내 쪽   (Local)  : {local_ip}:{local_port}   <- OS가 자동으로 고른 임시 포트")
    print(f"    상대 쪽 (Foreign): {remote_ip}:{remote_port}")

def fetch(host: str, path: str = "/", port: int = HTTP_PORT) -> str:
    ip = resolve(host)
    print(f"[1] DNS 조회   : {host} -> {ip}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:    # AF_INET = IPv4, SOCK_STREAM = TCP. with를 벗어나면 close()
        sock.settimeout(5)    # 5초 안에 응답이 없으면 예외 (무한 대기 방지)
        sock.connect((ip, port))    # 이 줄에서 3-way Handshake
        print("[2] TCP 연결   : 3-way Handshake 완료")
        show_socket_info(sock)

        request = build_http_request(host, path)
        sock.sendall(request)
        print(f"[3] 요청 전송   : {len(request)} bytes")

        chunks = []
        while True:    # 응답은 한 번에 오지 않고 여러 조각으로 나뉘어 옴
            data = sock.recv(BUFFER_SIZE)
            if not data:    # b''이면 서버가 연결을 끊은 것
                break
            chunks.append(data)
        total = sum(len(c) for c in chunks)
        print(f"[4] 응답 수신   : {len(chunks)}개 조각, 총 {total} bytes")
    print("[5] 연결 종료   : with 블록을 벗어나면 close()")
    return b"".join(chunks).decode("utf-8", errors="replace")

def main() -> None:
    host = sys.argv[1] if len(sys.argv) > 1 else "example.com"
    print(f"=== {host}:{HTTP_PORT} 에 직접 HTTP 요청 보내기 ===")
    try:
        response = fetch(host)
    except NotImplementedError as e:
        print(f"[미완성] {e}")
        return
    except socket.gaierror:
        print("[오류] DNS 조회 실패: 도메인 이름이나 인터넷 연결을 확인하세요.")
        return
    except (socket.timeout, ConnectionError, OSError) as e:
        print(f"[오류] 연결 실패: {e}")
        return

    # 응답 = 헤더 + 빈 줄 + 본문
    header, _, body = response.partition("\r\n\r\n")
    print("\n--- 응답 헤더 ---")
    print(header)
    print(f"\n--- 본문 앞부분 (전체 {len(body)}자) ---")
    print(body[:300])

if __name__ == "__main__":
    main()
