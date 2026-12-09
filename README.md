# socket-programming

> 7. AI 서비스 백엔드 개발 › 1-2 Network + 1-3 TCPServer · 2026-11-20
> 실습 원본: [thatzcool/network_programming](https://github.com/thatzcool/network_programming) `lab/`

- Python `socket` 모듈만으로 HTTP 요청, Echo 서버, 명령어 서버, 채팅 서버를 직접 만든 실습.
- `requests`나 FastAPI가 한 줄로 해 주는 일 밑에서 TCP 연결과 메시지 주고받기가 어떻게 일어나는지 손으로 따라가는 것이 목표.
- 앞 단원 1-2 Network는 실습 코드가 없어서 따로 저장소를 두지 않고, 이론을 [이론 요약](#네트워크-기초-1-2-network) 첫 칸에 합침.

## 폴더 구조

| 폴더 | 실습 내용 |
|---|---|
| labs_y1oo5b/lab1_socket_basics | • `my_network_info.py`: 내 컴퓨터 이름과 사설 IP 확인<br>• `raw_http_client.py`: socket으로 HTTP 요청을 직접 보내 DNS 조회부터 연결 종료까지 따라가기 |
| labs_y1oo5b/lab2_echo | • 받은 메시지를 그대로 돌려주는 Echo 서버와 클라이언트<br>• bind, listen, accept로 서버 소켓 열기 |
| labs_y1oo5b/lab3_protocol | • 메시지 끝을 정하는 규칙 두 가지: 줄바꿈(`\n`) 구분자, 4바이트 길이 헤더<br>• HELP, TIME, ECHO, UPPER, CALC, QUIT 명령어 서버와 클라이언트<br>• `stream_demo.py`: send 3번이 recv 1번에 붙어 오는 것과, LineReader로 다시 3줄로 나뉘는 것 관찰 |
| labs_y1oo5b/lab4_multi_client | • 손님마다 스레드를 하나씩 만들어 여러 명을 동시에 받는 Echo 서버<br>• `load_test.py`: 클라이언트 N명이 동시에 접속해 걸린 시간을 재는 도구 |
| labs_y1oo5b/lab5_chat | • 접속자 모두에게 메시지를 뿌리는(broadcast) 채팅 서버, 손님마다 스레드 하나<br>• 보내기와 받기 스레드를 나눈 클라이언트<br>• 닉네임 중복 막기, `/list`, `/quit` |
| labs_y1oo5b/lab6_tools | • `port_checker.py`: 포트를 동시에 점검해 OPEN, CLOSED, FILTERED 판정<br>• `morning_check.py`: DNS, PING, PORT를 계층별로 점검하고 원인 진단<br>• `udp_echo_server.py`, `udp_echo_client.py`: UDP Echo와 재전송 |
| labs_y1oo5b/practice1_health_check | • 웹서버 여러 대에 HTTP 요청을 보내 상태 코드와 응답 시간으로 UP, WARN, DOWN 판정<br>• `requests` 없이 socket만 사용 |
| labs_y1oo5b/practice2_stock | • 바코드 단말기가 TCP로 재고를 조회하고 입고, 출고를 기록하는 서버<br>• `test_stock.py`: 서버에 요청 13개를 보내 응답을 맞춰 보는 자동 채점 |

### 폴더 사이 관계

코드 의존 (실선: import, 굵은 선: 완성본 복사)

```mermaid
flowchart LR
    subgraph L3["lab3_protocol"]
        P3["protocol.py"]
        CS["command_server.py"] --> P3
        CC["command_client.py"] --> P3
        SD["stream_demo.py"] --> P3
    end
    subgraph L5["lab5_chat"]
        P5["protocol.py"]
        CHS["chat_server.py"] --> P5
        CHC["chat_client.py"] --> P5
    end
    subgraph PR2["practice2_stock"]
        P2["protocol.py"]
        SS["stock_server.py"] --> P2
        SC["stock_client.py"] --> P2
        TS["test_stock.py"] --> P2
    end
    subgraph L6["lab6_tools"]
        MC["morning_check.py"] --> PC["port_checker.py"]
    end
    P3 ==>|완성본 복사| P5
    P3 ==>|완성본 복사| P2
```

실행할 때 접속 (점선 라벨: 포트)

```mermaid
flowchart LR
    RHC["lab1 raw_http_client"] -.->|80| WEB[("외부 웹서버")]
    HC["practice1 health_check"] -.->|8080| HTTP[("python -m http.server")]
    EC["lab2 echo_client"] -.->|9000| ES["lab2 echo_server"]
    EC -.->|9002| TES["lab4 threaded_echo_server"]
    LT["lab4 load_test"] -.->|9000 비교| ES
    LT -.->|9002| TES
    CC["lab3 command_client"] -.->|9001| CS["lab3 command_server"]
    CHC["lab5 chat_client"] -.->|9003| CHS["lab5 chat_server"]
    MC["lab6 morning_check"] -.->|9002 점검| TES
    MC -.->|9003 점검| CHS
    UC["lab6 udp_echo_client"] -.->|9004 UDP| US["lab6 udp_echo_server"]
    SC["practice2 stock_client"] -.->|9100| SS["practice2 stock_server"]
    TS["practice2 test_stock"] -.->|9100| SS
```

- `protocol.py` 세 개는 같은 줄 단위 프로토콜이라 lab3 것만 읽으면 됨. lab3에만 길이 헤더 방식(`send_msg`, `recv_msg`)이 더 있음.
- `stream_demo.py`와 practice2 서버는 둘 다 9100을 써서 같이 켜면 안 됨.

## [이론 요약](https://claude.ai/artifact/AeQQ6CKYvNA6ebjctjrMmx)

### 네트워크 기초 (1-2 Network)

- 계층으로 나누는 까닭: "인터넷이 안 돼요"의 원인(케이블, Wi-Fi, IP 설정, 라우팅, 포트 차단, 서버 장애)이 달라도 증상은 같아서, 아래 계층부터 하나씩 확인함
    - OSI 7계층을 실제로는 TCP/IP 4계층(응용, 전송, 인터넷, 네트워크 접근)으로 묶어 씀
- 캡슐화: 보낼 데이터에 계층마다 헤더를 바깥으로 덧붙임
    - 안쪽부터 데이터 → TCP 헤더(포트, 순서 번호) → IP 헤더(출발지, 목적지 IP) → MAC 헤더(이번 구간 장비 주소)
    - 장비를 하나 지날 때마다 MAC 헤더는 새로 바뀌고, 목적지 IP는 서버까지 그대로
    - 받는 쪽은 바깥부터 거꾸로 벗김(역캡슐화)
- 주소 세 가지
    - MAC 주소: 랜카드에 붙은 고유 번호(`A4-B1-C2-D3-E4-F5` 꼴). 같은 네트워크 안에서 다음 장비를 찾을 때 씀
    - IP 주소: 네트워크에서 장비의 위치. `ipconfig`로 확인
        - ARP(Address Resolution Protocol, 주소 결정 프로토콜): IP → MAC 변환. `arp -a`로 확인
        - 외부 서버로 보낼 때는 서버의 MAC이 아니라 기본 게이트웨이(공유기)의 MAC을 찾음
    - 포트: 한 컴퓨터 안의 어느 프로그램인지(0~65535)
        - 0~1023은 잘 알려진 포트(SSH 22, DNS 53, HTTP 80, HTTPS 443)라 직접 만든 서버에는 안 씀
- IP만으로는 부족해서 위에 TCP를 얹음
    - IP는 패킷이 사라져도 모르고, 순서도 안 지키고, 같은 IP의 프로그램을 구분 못 함
    - TCP가 포트로 프로그램을 구분하고, 순서 번호로 조각을 다시 맞추고, 안 온 조각은 다시 보냄
    - UDP는 연결, 확인, 재전송을 다 뺀 대신 빠름. DNS, 스트리밍, 온라인 게임에 씀
- DNS(Domain Name System): 외우기 어렵고 바뀔 수도 있는 IP 대신 도메인을 쓰게 해 줌. DNS 서버가 도메인 → IP로 바꿔 줌
- 점검 명령
    - `ping`: ICMP로 응답이 오는지와 왕복 시간 확인. TTL은 패킷이 라우터를 몇 번 더 지날 수 있는지
    - `netstat -ano`: 연결 상태와 포트를 쓰는 프로세스 PID. `taskkill /PID 번호 /F`로 종료
- Public IP와 Private IP
    - Public IP: 인터넷에서 전 세계에 하나뿐인 주소. 보통 ISP가 나눠 줌
    - Private IP: 조직 안에서만 쓰는 주소(RFC 1918 대역). 인터넷과 직접 통신 못 해서 공유기가 Public IP로 바꿔 내보냄
    - ISP(Internet Service Provider, 인터넷 서비스 제공자): KT, SK, LG U+처럼 인터넷에 붙게 해 주는 관문
        - ISP끼리는 IX(Internet Exchange, 인터넷 연동 지점)에서 서로의 IP 목록을 주고받아 다른 회사 망과도 통신됨
- 네트워크 확장
    - 같은 네트워크(같은 IP 대역)는 스위치끼리 케이블만 이으면 늘어남(브릿지 환경, 2계층 MAC 기준)
    - 다른 네트워크(`192.168.1.0`과 `192.168.2.0`)는 같은 방에 있어도 라우터가 있어야 통신됨(3계층 IP 기준)
    - 게이트웨이는 다른 네트워크로 나가는 문이라는 역할, 라우터는 그 역할을 하는 장비 중 하나
        - 집에서는 공유기가 둘 다. 회사에서는 방화벽이 게이트웨이이고 라우터는 내부 경로만 맡기도 함
    - 인터넷은 수많은 라우터로 이어진 Public 네트워크
- 라우팅: 목적지 네트워크까지 갈 경로를 고르는 일
    - 라우팅 테이블: 목적지 네트워크, 서브넷 마스크, 다음 라우터(또는 나갈 포트), 메트릭(거리 비용)을 적은 이정표. 경로가 여럿이면 메트릭이 낮은 쪽
    - 테이블을 채우는 방법 세 가지
        - Connected: 직접 붙은 네트워크는 자동 등록
        - Static(정적): 관리자가 경로를 손으로 입력. 종이 지도처럼 안 바뀜
        - Dynamic(동적): 라우터끼리 라우팅 프로토콜(RIP, OSPF, BGP)로 정보를 주고받아 스스로 배움. 내비게이션처럼 바뀐 길을 따라감
- 1-2 Network의 Packet Tracer 실습(정적, 동적 라우팅) 파일은 강사님 배포본이라 올리지 않음

### 소켓과 TCP 연결

- 소켓(socket): 프로그램이 네트워크로 데이터를 주고받는 끝점
    - 주소는 IP + 포트
        - IP는 어느 컴퓨터, 포트는 그 안의 어느 프로그램
        - `127.0.0.1`(localhost)은 나 자신. 랜카드 밖으로 나가지 않음
        - 사설 IP(10.x, 172.16~31.x, 192.168.x)는 공유기 안에서만 쓰는 주소
    - `socket.socket(AF_INET, SOCK_STREAM)`은 IPv4 + TCP 소켓
- `requests.get()` 한 줄 뒤에서 일어나는 일
    - ① DNS 조회: `socket.gethostbyname()`으로 도메인 → IP
    - ② TCP 연결: `connect()` 순간 3-way Handshake (SYN → SYN+ACK → ACK)
    - ③ 요청 전송: HTTP 요청은 `\r\n`으로 줄을 나눈 문자열
        - 헤더 끝은 빈 줄(`\r\n\r\n`)
        - 네트워크로는 bytes만 보낼 수 있어서 `.encode()`
    - ④ 응답 수신: `recv()`를 반복해 조각을 모음
        - 응답은 한 번에 오지 않고 여러 조각으로 나뉘어 옴
        - `recv()`가 `b''`(빈 bytes)를 돌려주면 상대가 연결을 끊은 것
    - ⑤ 연결 종료: `close()`로 4-way 종료 시작
        - `with socket.socket(...) as sock:`을 쓰면 블록을 벗어날 때 자동으로 닫힘
- `settimeout(5)`: 5초 안에 응답이 없으면 예외. 무한 대기를 막음

### 에코 서버와 클라이언트

- 서버 흐름: `socket()` → `bind()` → `listen()` → `accept()` → `recv()`/`sendall()` → `close()`
    - `bind()`: 이 IP:포트를 내가 쓰겠다고 OS에 등록
        - `127.0.0.1`에 bind하면 내 PC 안에서만, `0.0.0.0`이면 다른 PC에서도 접속 가능
    - `listen()`: 접속 대기 시작. 이때부터 LISTENING
    - `accept()`: 손님이 올 때까지 멈춤(blocking)
        - 손님마다 새 소켓(conn)을 돌려줌
- 클라이언트 흐름: `socket()` → `connect()` → `sendall()` → `recv()` → `close()`
    - bind, listen이 없음. 내 쪽 포트는 OS가 임시 포트로 자동 배정
- 소켓이 두 종류
    - 리스닝 소켓(server_sock): 포트를 차지하고 접속만 받음
    - 연결 소켓(conn): 손님 한 명과 실제로 대화함. recv, sendall은 항상 conn으로
- `SO_REUSEADDR`: 서버를 껐다 바로 켤 때 "포트 사용 중" 오류가 안 나게 함
- `netstat -an | findstr 9000`으로 상태 확인
    - LISTENING: 서버가 접속을 기다리는 중
    - ESTABLISHED: 연결되어 대화 중
        - 같은 PC에서 돌리면 연결 하나가 서버 쪽, 클라이언트 쪽 두 줄로 보임
    - TIME_WAIT: 먼저 끊은 쪽이 잠깐 남겨 두는 상태
- 한계: 한 번에 한 명만 처리
    - 서버가 첫 손님의 recv 반복에 묶여 다음 `accept()`를 못 부름

### 애플리케이션 프로토콜 설계

- TCP는 스트림(물줄기)
    - 보낸 횟수와 받는 횟수가 같지 않음
        - `send("안녕")`, `send("하세요")`가 `recv()` 한 번에 "안녕하세요"로 올 수도, "안" / "녕하세요"로 나뉘어 올 수도 있음
            - `stream_demo.py`에서 3번 보낸 "안녕", "하세요", "반갑습니다"가 `recv()` 1번에 한 덩어리로 옴
    - 그래서 메시지가 어디서 끝나는지 우리가 규칙으로 정해야 함
- 방법 1. 구분자: 메시지 끝에 `\n`을 붙임
    - 받는 쪽은 `LineReader`가 받은 조각을 버퍼에 쌓다가 `\n`이 나올 때마다 한 줄씩 잘라 줌
    - 메시지 안에 줄바꿈이 있으면 쪼개지므로 보내기 전에 공백으로 바꿈
- 방법 2. 길이 헤더: 앞 4바이트에 본문 길이를 적고 그만큼만 읽음
    - `struct.Struct("!I")`: `!`는 네트워크 바이트 순서(빅엔디안), `I`는 4바이트 부호 없는 정수
    - `recv_exact`: 정확히 n바이트를 채울 때까지 recv 반복
- 명령어 서버의 응답 규칙
    - 요청도 응답도 한 줄, 응답은 `OK` 또는 `ERR`로 시작
    - 명령 처리(`dispatch`)를 네트워크 코드와 나눠 두면 서버 없이 함수만 따로 테스트할 수 있음
    - 받은 문자열을 `eval()`로 계산하면 안 됨. 보낸 사람이 아무 코드나 실행할 수 있게 됨
- HTTP도 같은 고민을 푼 프로토콜
    - 헤더는 `\r\n` 구분자, 헤더 끝은 빈 줄, 본문 길이는 `Content-Length` 헤더

### 다중 클라이언트 처리

- 손님마다 스레드 하나
    - 메인 스레드는 `accept()`만 반복하고, 받은 conn은 새 스레드의 `handle_client`에 넘김
    - `daemon=True`면 메인 스레드가 끝날 때 같이 끝남
    - 리스닝 소켓에 `settimeout(1.0)`을 걸면 `accept()`가 1초마다 깨어남
        - Windows에서는 `accept()`에 멈춘 동안 Ctrl+C가 안 먹혀서, 이렇게 해야 종료가 됨
    - 연결 소켓에도 timeout(60초)을 걸어 말없이 붙어만 있는 손님을 정리함
- 접속자 수 같은 공유 값은 `with self.lock:` 안에서 바꿈
    - `self.active += 1`은 읽기, 더하기, 쓰기 세 단계라 두 스레드가 동시에 하면 하나가 사라질 수 있음(race condition, 경쟁 조건)
- 여러 스레드가 같은 dict(접속자 목록)를 만지면 `threading.Lock`으로 보호
    - 닉네임 중복 확인과 등록은 lock 안에서 한 번에
        - 사이에 다른 스레드가 끼면 같은 닉네임이 둘 생김
    - broadcast할 때는 목록 복사본만 lock 안에서 만들고, 보내기는 lock 밖에서
        - 보내기가 느려도 다른 스레드가 오래 기다리지 않게
- 클라이언트도 스레드 두 개
    - `input()`은 Enter를 칠 때까지 멈춰서, 그동안 온 남의 메시지를 못 받음
    - 그래서 받기 전용 스레드가 `recv`를 계속 돌리고, 메인 스레드는 입력과 보내기만 함
    - 두 스레드는 `threading.Event`로 연결 상태를 공유함
- 다른 PC에서 접속하려면
    - 서버는 `0.0.0.0`에 bind, 클라이언트는 서버 PC의 사설 IP로 connect
    - Windows 방화벽에서 개인 네트워크 허용

### UDP와 네트워크 점검

- UDP(`SOCK_DGRAM`): 연결 없이 보내는 프로토콜
    - `listen()`, `accept()`, 3-way Handshake가 없음
    - `recvfrom()`은 데이터와 보낸 사람 주소를 같이 받고, `sendto(data, addr)`는 보낼 때마다 받는 주소를 지정
    - 받았는지 확인하지 않음
        - 서버가 꺼져 있어도 `sendto()`는 성공함
        - 그래서 응답을 기다리는 timeout과 재전송을 프로그램이 직접 만들어야 함
- 포트 상태 세 가지 (`connect_ex()`는 실패해도 예외 대신 오류 번호를 돌려줌)
    - OPEN: 연결 성공. 그 포트에 LISTENING 하는 프로그램이 있음
    - CLOSED: 즉시 거절(RST). 서버는 살아 있지만 그 포트를 쓰는 프로그램이 없음
    - FILTERED: 시간 초과. 방화벽이 패킷을 말없이 버리고 있을 가능성
    - 여러 포트는 `ThreadPoolExecutor`로 동시에 점검
        - 차례로 하면 FILTERED 포트마다 timeout만큼 기다림
    - 내 PC나 점검 허가를 받은 서버에만 씀. 허가 없는 스캔은 법적 문제가 될 수 있음
- 계층별로 점검하면 원인이 좁혀짐
    - ① DNS(응용 계층): 도메인 → IP가 되는가
    - ② PING(네트워크 계층): ICMP 응답이 오는가
    - ③ PORT(전송 계층): 서비스 포트에 TCP 연결이 되는가
        - PING은 되는데 443이 안 되면 서버는 살아 있고 웹 서비스나 방화벽 문제
        - IP로 PING은 되는데 도메인이 안 되면 DNS 설정 문제

## 생각해 본 것

**1. (/lab1_socket_basics) 요청에서 `Connection: close` 줄을 지우면 어떻게 될까?**

HTTP/1.1은 기본이 연결 유지(keep-alive)라, 이 줄이 없으면 서버가 응답을 보낸 뒤에도 연결을 끊지 않음.
`fetch()`는 `recv()`가 `b''`를 줄 때까지 반복하는데 서버가 안 끊으니 `b''`가 안 옴. 응답을 다 받고도 계속 기다리다가 `settimeout(5)`에 걸려 timeout이 나거나, 서버가 정한 유지 시간이 지나 끊을 때에야 끝남.
연결을 유지하려면 "끝"을 연결 종료가 아니라 `Content-Length`만큼 읽었는지로 판단해야 함. lab3에서 메시지 끝을 정하는 규칙을 따로 만드는 것과 같은 이야기.

**2. (/lab2_echo) 클라이언트를 2개 켜면 두 번째는 왜 응답이 없을까?**

두 번째 클라이언트도 `connect()`는 바로 성공함. 3-way Handshake는 OS가 해 주고 연결은 `listen()` 대기열에 들어가 있음.
그런데 서버는 `handle_client` 안에서 첫 번째 클라이언트와 `recv` 반복 중이라 다음 `accept()`를 부르지 않음. 그래서 두 번째가 보낸 메시지는 대기열에 쌓이기만 하고 답이 없음.
첫 번째가 끊어야 그다음 `accept()`로 넘어감. 손님마다 스레드를 두는 lab4, lab5가 이걸 푸는 방법. (16번에서 직접 확인함)

**3. (/lab4_multi_client) 같은 5명을 lab2 서버와 lab4 서버에 동시에 붙이면 시간이 얼마나 다를까?**

`load_test.py`로 5명이 동시에 접속해 각자 3번씩(사이 0.2초) 보내고 돌려받게 함. 한 명이 끝나는 데 0.6초쯤 걸림.
lab4 서버는 손님마다 스레드가 따로 맡아서 5명 모두 0.61초에 끝남. 전체 0.62초.
lab2 서버는 한 명이 끝나야 다음 `accept()`를 해서 0.61, 1.21, 1.81, 2.41, 3.02초로 한 명씩 0.6초씩 밀림. 전체 3.02초로 손님 수에 비례해 늘어남.
먼저 끝난 순서가 client 번호 순이 아닌 것도 보임. 스레드 5개가 거의 동시에 connect해서 누가 먼저 `accept()`될지는 그때그때 다름.

```text
직접 돌려 본 결과 (python load_test.py --clients 5)
--port 9002 (lab4)   client-1~5 모두 0.61s OK              전체 소요 0.62s
--port 9000 (lab2)   client-5 0.61s, 1 1.21s, 3 1.81s, 4 2.41s, 2 3.02s   전체 소요 3.02s
```

**4. (/lab5_chat) 채팅 클라이언트는 왜 받기 스레드를 따로 둘까?**

`input()`은 Enter를 칠 때까지 멈춰 있어서, 한 스레드로는 그동안 남의 메시지를 `recv` 못 함. 받기 전용 스레드를 두니 입력을 기다리는 중에도 남의 메시지가 바로 찍힘.
서버 1개, 클라이언트 3개로 혼자 테스트함. B가 이미 있는 `철수`로 들어가려다 거절되고 `영희`로 다시 들어감. C(민수)를 창 닫기처럼 강제 종료하자 나머지 두 명에게 퇴장 알림이 감.

```text
netstat -an | findstr 9003   (3명 접속 중)
  TCP    0.0.0.0:9003           0.0.0.0:0              LISTENING
  TCP    127.0.0.1:9003         127.0.0.1:52425        ESTABLISHED
  TCP    127.0.0.1:9003         127.0.0.1:52426        ESTABLISHED
  TCP    127.0.0.1:9003         127.0.0.1:52427        ESTABLISHED
  TCP    127.0.0.1:52425        127.0.0.1:9003         ESTABLISHED
  TCP    127.0.0.1:52426        127.0.0.1:9003         ESTABLISHED
  TCP    127.0.0.1:52427        127.0.0.1:9003         ESTABLISHED
```

서버 쪽 줄 3개 + 클라이언트 쪽 줄 3개. 같은 PC라 연결 하나가 두 줄로 보임. 접속자 수는 서버 포트 `:9003`이 앞에 있는 ESTABLISHED 줄 수.

**5. (/lab6_tools) 내 PC의 닫힌 포트가 왜 CLOSED가 아니라 FILTERED로 나올까?**

`port_checker.py`를 기본 timeout 1초로 돌리니, 아무것도 안 켠 9001, 9003, 9004가 CLOSED가 아니라 FILTERED로 나옴. 내 PC라 방화벽이 막을 일도 없음.
같은 9001을 timeout 3초로 다시 재 보니 2035ms 뒤 `connect_ex`가 10061(연결 거부)을 돌려주고 CLOSED로 나옴.
Windows는 거절(RST)을 받아도 SYN을 몇 번 더 보내 보고 약 2초 뒤에 포기함. 그래서 1초 timeout이 먼저 끝나 시간 초과(FILTERED)로 잘못 판정됨. practice1에서 닫힌 포트가 1ms가 아니라 약 2초 걸렸던 것(11번)과 같은 현상.
Windows에서 CLOSED와 FILTERED를 제대로 나누려면 timeout을 2초보다 길게 줘야 함. 대신 진짜 FILTERED 포트는 그만큼 오래 기다림.

**6. (/lab6_tools) UDP 서버를 끈 채로 보내면 어떻게 될까?**

TCP는 서버가 없으면 `connect()`에서 바로 ConnectionRefusedError가 났지만, UDP는 연결 단계가 없어서 `sendto()`가 그냥 성공함.
안 갔다는 건 응답을 기다려 봐야 알 수 있음. 클라이언트는 3번 다시 보내 보고 `[실패] 응답을 받지 못했습니다`로 끝남.
Windows에서는 timeout이 아니라 `recvfrom()`에서 ConnectionResetError가 남. 닫힌 UDP 포트에 보내면 상대 OS가 ICMP Port Unreachable을 돌려주고, Windows가 그걸 다음 recv의 오류로 알려 줘서.

```text
직접 돌려 본 결과
서버 켬:  [응답] 안녕 UDP
서버 끔:  1번째: 서버 포트가 닫혀 있음, 재전송... (3번) → [실패] 응답을 받지 못했습니다
```

**7. (/practice1_health_check) 요청 끝의 빈 줄 `\r\n`을 빼먹으면?**

마지막 빈 줄이 없으면 서버는 헤더가 아직 안 끝난 줄 알고 다음 줄을 계속 기다림.
그래서 응답이 안 오고 3초(TIMEOUT) 뒤 socket.timeout이 남. 서버는 살아 있는데 DOWN(시간 초과)으로 잘못 판정됨.
직접 해 보니 정상 요청은 11ms에 `HTTP/1.0 200 OK`, 빈 줄을 뺀 요청은 3018ms 뒤 timeout.

**8. (/practice1_health_check) 전체 응답이 아니라 첫 줄만 읽고 끊어도 되는 이유는?**

판정에 필요한 건 상태 코드뿐이고 그건 응답 첫 줄에 있음.
본문까지 다 받으면 페이지가 클수록 시간이랑 트래픽만 늘어나고, 응답 시간(ms)도 서버 상태가 아니라 페이지 크기에 따라 달라짐.
첫 줄을 읽고 with 블록이 끝나면 close되고 남은 데이터는 버려져서 문제없음.
직접 해 보니 50MB 페이지에서 첫 줄만 읽으면 24ms, 끝까지 받으면 235ms.

**9. (/practice1_health_check) `split(" ", 2)`로 두 번만 자르는 이유는?**

상태 줄은 버전, 코드, 이유 문구 세 칸인데 이유 문구(`File not found`)에는 띄어쓰기가 들어감.
두 번만 자르면 이유 문구가 한 덩어리로 남아서 항상 [버전, 코드, 이유 문구] 세 칸으로 나옴.
`split()`으로 다 잘라도 코드는 두 번째 칸이라 꺼낼 수는 있지만, 이유 문구가 조각나서 칸 수가 서버마다 달라짐.
형식이 이상한 줄(웹서버 말고 SSH 같은 게 떠 있을 때 등)은 ValueError를 내서 `check()`에서 DOWN으로 처리됨.

**10. (/practice1_health_check) 404, 500은 왜 DOWN이 아니라 WARN일까?**

응답이 왔다는 건 DNS, TCP 연결, 웹서버 프로그램까지 다 살아 있다는 뜻이라 DOWN은 아님.
그래도 원하는 페이지는 못 받았으니 UP도 아님. 404는 주소 문제, 500은 서버 안 코드 오류.
WARN으로 따로 나누면 할 일이 달라짐. DOWN은 서버, 네트워크 쪽(서버 켜기, 방화벽), WARN은 앱, 페이지 쪽(주소, 코드 수정).
3xx는 다른 주소로 가라는 정상 안내라 UP. 직접 해 보니 폴더 주소에 `/`를 빼고 요청하면 301이 나오고 UP으로 판정됨.

**11. (/practice1_health_check) 연결 거부는 금방 끝나는데, 방화벽이 막은 서버는 왜 3초가 걸릴까?**

닫힌 포트는 상대 OS가 바로 거절(RST)을 돌려줘서 금방 연결 거부로 끝남.
방화벽은 SYN을 아무 말 없이 버려서 거절도 응답도 안 옴. 그래서 TIMEOUT 3초를 다 기다리고 시간 초과가 남.
직접 해 보니 응답 없는 주소(10.255.255.1)는 3013ms 뒤 시간 초과.
다만 Windows에서는 닫힌 포트도 1ms가 아니라 약 2초 걸림(2033~2078ms). Windows는 거절을 받아도 SYN을 몇 번 더 보내 보고 포기해서 그런 것. 그래도 시간 초과보다는 빠르고 판정은 맞음.

```text
직접 돌려 본 결과 (테스트 웹서버 켠 상태)
UP     127.0.0.1:8080/                  127.0.0.1        200   22.6ms  HTTP/1.0 200 OK
WARN   localhost:8080/no-such-page      127.0.0.1        404  123.4ms  HTTP/1.0 404 File not found
DOWN   127.0.0.1:8081/                  127.0.0.1          - 2033.5ms  연결 거부 (서버 꺼짐/포트 닫힘)
DOWN   intranet.invalid:80/             -                  -    6.2ms  DNS 실패
UP 1 · WARN 1 · DOWN 2  (총 4대)
```

**12. (/practice1_health_check) 대상이 100대라면 최악의 경우 몇 초 걸릴까?**

하나씩 차례로 점검해서 최악이면 대상마다 3초씩 기다림. 100 × 3초 = 300초(5분).
settimeout은 connect, recv 하나하나에 따로 걸려서, 연결은 됐는데 응답이 없으면 대상 하나에 6초까지 감. 그러면 600초(10분).
DNS 조회(gethostbyname)에는 settimeout이 안 걸려서 더 길어질 수도 있음.
스레드로 동시에 돌리면 거의 가장 느린 한 대 시간만 걸림. 직접 해 보니 응답 없는 5대가 하나씩은 15.0s, 스레드 5개로는 3.0s.

**13. (/practice2_stock) 수량을 `int()`로 바뀌는지만 보면 안 되고 `isdigit()`을 먼저 보는 이유는?**

`int()`는 `"-3"`, `"+5"`, `" 7 "`, `"1_000"`도 숫자로 바꿔 줌. 그래서 `int()`만 보면 음수나 이상한 입력이 통과함.
`isdigit()`은 숫자 글자로만 되어 있는지 봐서 부호, 소수점, 공백, `_`가 있으면 걸러짐.
그래도 `"0"`은 `isdigit()`이 True라 1 이상인지 따로 확인함.
`"²"`(윗첨자)는 `isdigit()`이 True인데 `int()`는 못 바꿔서 `isascii()`도 같이 봄.

**14. (/practice2_stock) IN, OUT을 ① 인자 개수 → ② 상품 존재 → ③ 수량 형식 → ④ 재고 부족 순으로 검사하는 이유는?**

검사 하나에 걸리면 바로 ERR을 돌려주고 끝나서, 여러 개가 같이 틀리면 먼저 검사한 것만 보임.
인자 개수를 맨 먼저 봐야 `args[1]`을 꺼낼 때 IndexError가 안 남. 순서를 바꿔 보니 `IN A100`에서 IndexError로 터짐.
상품을 수량보다 먼저 봐야 `IN Z999 abc`에서 없는 상품이 나옴. 바꾸면 수량 오류가 먼저 나와서 바코드를 잘못 찍은 걸 놓침.
재고 부족은 수량이 제대로 된 숫자여야 비교할 수 있어서 맨 마지막.
직접 해 보니 서버를 안 켜고 `handle_command`만 불러도 채점 13개가 다 맞음.

**15. (/practice2_stock) 단말기가 QUIT 없이 끊으면 `handle_client`는 어떻게 끝나고, 서버는 왜 안 죽어야 할까?**

QUIT을 보내면 서버가 `OK BYE`를 보내고 먼저 끊음. 그 뒤 클라이언트 `read_line`은 None을 받음.
QUIT 없이 `close()`로 끊으면 recv가 `b""`를 돌려줘서 `read_line`이 None → 반복이 끝나고 `[종료]`가 찍힘.
그런데 프로세스를 강제로 죽이면(창 닫기) Windows는 정상 종료 대신 RST를 보내서 recv에서 ConnectionResetError가 남. 응답을 다 읽은 뒤에 죽여도 그럼.
lab3 `handle_client`처럼 except 없이 두면 이 예외가 accept 반복까지 올라가서 서버가 죽음. 해 보니 다음 단말기는 연결 거부(10061)가 뜸.
그래서 ConnectionError로 잡아서 그 단말기만 끝내고 서버는 다음 단말기를 받게 함. `with conn`이라 어느 쪽으로 끝나도 소켓은 닫힘.
로그는 `send_line` 전에 찍어서, 보내다 끊겨도 뭘 처리했는지 남음.

**16. (/practice2_stock) 한 번에 한 대씩 처리하는 구조에서 단말기 두 대가 동시에 붙으면 어떻게 될까?**

두 번째 단말기도 connect는 바로 성공함. `listen()` 대기열에 들어가 있어서. 그런데 서버가 `handle_client` 안에서 첫 단말기와 대화 중이라 accept를 안 해서 요청을 보내도 응답이 안 옴.
해 보니 B는 3초 동안 응답이 없다가 A가 QUIT하자마자 바로 응답을 받음. 서버 로그도 A `[종료]` 다음에 B `[접속]`이 찍힘.
그래서 단말기 하나가 QUIT 안 하고 켜 둔 채로 있으면 다른 단말기는 계속 멈춰 있음. 스레드와 Lock으로 푸는 문제.
Windows는 `SO_REUSEADDR` 때문에 같은 포트로 서버를 하나 더 켜도 오류가 안 남. netstat에 LISTENING이 PID가 다른 두 줄로 뜸.
옛 서버를 안 끄고 다시 켜면 재고가 바뀐 옛 서버로 붙어서 채점이 틀릴 수 있으니, 다시 켜기 전에 netstat로 LISTENING이 한 줄인지 확인.

## 실행 방법

외부 라이브러리 없이 표준 라이브러리만 씀. Python 3.10 이상(`str | None` 문법).
서버와 클라이언트를 터미널 두 개에 따로 켬.

```powershell
cd labs_y1oo5b\lab1_socket_basics
python my_network_info.py
python raw_http_client.py               # 기본 example.com. 다른 HTTP 사이트: python raw_http_client.py neverssl.com

cd labs_y1oo5b\lab2_echo                # lab3도 같은 방법 (command_server.py, command_client.py)
python echo_server.py                   # 터미널 A
python echo_client.py                   # 터미널 B
netstat -an | findstr 9000              # 터미널 C: 연결 상태 확인

cd labs_y1oo5b\lab3_protocol
python stream_demo.py                   # 서버와 클라이언트를 한 프로그램 안에서 돌림. 9100 포트를 써서 practice2 서버와 동시에 켜지 않기

cd labs_y1oo5b\lab4_multi_client
python threaded_echo_server.py          # 터미널 A
python load_test.py --clients 5         # 터미널 B. lab2 서버와 비교: --port 9000
python ..\lab2_echo\echo_client.py 9002 # 터미널 C, D: 직접 여러 명 접속

cd labs_y1oo5b\lab5_chat
python chat_server.py                   # 터미널 A. 화면에 다른 PC용 접속 명령이 나옴
python chat_client.py                   # 터미널 B, C. 다른 PC에서는 python chat_client.py <서버 IP>

cd labs_y1oo5b\lab6_tools
python port_checker.py                  # 127.0.0.1 기본 포트. 직접 지정: python port_checker.py 127.0.0.1 22 80 9000-9003
python morning_check.py                 # 점검 대상은 파일 안 TARGETS를 환경에 맞게 수정
python udp_echo_server.py               # 터미널 A
python udp_echo_client.py               # 터미널 B. 서버를 끄고도 보내 보기

cd labs_y1oo5b\practice1_health_check
python -m http.server 8080              # 터미널 A: 점검 대상 테스트 웹서버
python health_check.py                  # 터미널 B

cd labs_y1oo5b\practice2_stock
python stock_server.py                  # 터미널 A
python test_stock.py                    # 터미널 B: 자동 채점. 서버를 새로 켠 직후에 실행
python stock_client.py                  # 터미널 B: 직접 입력해 보기
```

- 포트: Echo 9000, 명령어 9001, 멀티 Echo 9002, 채팅 9003, UDP Echo 9004, 재고 9100.
- `port_checker.py`는 내 PC나 점검 허가를 받은 서버에만 씀.
- 채점: `test_stock.py` 13개 모두 통과.

## 헷갈렸던 개념

- **스레드(thread)**
    - 한 프로세스 안에서 메모리를 공유하며 따로 실행되는 작업 흐름 단위.
        - 메모리를 공유해서 lab5의 접속자 dict를 모든 스레드가 같이 봄. 그래서 Lock이 필요함.
    - 생성(New) → 실행 대기(Runnable) → 실행(Running) → 대기, 블록(Blocked/Waiting) → 종료(Terminated)로 상태가 바뀜.
        - `accept()`, `recv()`, `input()`에서 멈춰 있는 동안이 블록 상태.
- **CPU를 내준다**
    - 스레드가 실행을 멈추고, 스케줄러가 다른 스레드에 CPU 코어 사용 차례를 넘기는 것.
        - 블록된 스레드는 CPU를 내주고 기다림. 그래서 손님마다 스레드를 둬도 대부분은 recv에서 쉬고 있음.
    - 스레드 설명에 `yield`가 나오는 까닭: 실행 중인 흐름이 스스로 양보하고 멈췄다가 이어 가는 개념이라서.
- **HTTP**
    - 웹에서 클라이언트가 요청하고 서버가 응답하는 방식을 정한 통신 규칙(HyperText Transfer Protocol).
        - TCP 위에서 동작하는 텍스트 프로토콜. lab1에서 그 문자열을 socket으로 직접 보내 봄.
        - 요청마다 독립(stateless). 보안판은 HTTPS(443).
