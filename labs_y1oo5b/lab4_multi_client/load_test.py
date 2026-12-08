import argparse
import socket
import threading
import time

def worker(client_id: int, host: str, port: int, rounds: int, results: list) -> None:    # 클라이언트 한 명: 접속 → rounds번 보내고 돌려받기
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=30) as sock:
            for i in range(rounds):
                msg = f"client-{client_id} msg-{i}"
                sock.sendall(msg.encode("utf-8"))
                reply = sock.recv(1024).decode("utf-8", errors="replace")
                if reply != msg:    # 받은 값이 보낸 값과 같은지 확인
                    raise ValueError(f"응답 불일치: {reply!r}")
                time.sleep(0.2)
        results.append((client_id, time.perf_counter() - start, "OK"))
    except (OSError, ValueError) as e:
        results.append((client_id, time.perf_counter() - start, f"{type(e).__name__}: {e}"))

def main() -> None:
    parser = argparse.ArgumentParser(description="동시 접속 테스트")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9002)
    parser.add_argument("--clients", type=int, default=5)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()

    results: list = []
    threads = [
        threading.Thread(target=worker, args=(i, args.host, args.port, args.rounds, results))
        for i in range(1, args.clients + 1)
    ]
    t0 = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    total = time.perf_counter() - t0

    for cid, elapsed, status in sorted(results):
        print(f"  client-{cid:<3} {elapsed:6.2f}s  {status}")
    print(f"총 {args.clients}명 × {args.rounds}회  전체 소요 {total:.2f}s")

if __name__ == "__main__":
    main()
