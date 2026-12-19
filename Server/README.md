# Guest matchmaking · مطابقة الضيوف

يقترن أول لاعبين ينتظران على الخادم نفسه مع إعدادات وقت ونمط متطابقة. حدّث الخادم عند استخدام الإصدار الثالث لتفعيل الانسحاب والأنماط الجديدة. يختار الخادم اللون والوضعية عشوائيًا ويتحقق من النقلات. لا حسابات أو دردشة أو تقييم عام. استخدم اسمًا مستعارًا فقط. شغّل الخدمة خلف HTTPS وأضف رابطًا ينتهي بـ `/match` إلى إعدادات اللعبة. يجب أن يستخدم اللاعبان الرابط نفسه.

## Run one instance

The Swift process owns in-memory queues grouped by variant and time control. A Python 3.10+ standard-library HTTP adapter serializes requests to it. Build from the repository root on Linux with Swift 5.9+ or macOS with Xcode.

```sh
swiftc -O Models/*.swift Engine/*.swift Server/main.swift -o Server/arbiter
python3 Server/service.py
```

In another terminal, use an empty queue for this two-client smoke test.

```sh
python3 Server/check.py
```

The optional container binds to the host loopback interface.

```sh
docker build -t dachess-match -f Server/Dockerfile .
docker run -d --name dachess-match --restart unless-stopped -p 127.0.0.1:9000:9000 dachess-match
```

## Make the queue reachable

Point DNS for a domain you control to the host. Terminate TLS on the same machine. For example, replace the domain below with yours in an Nginx HTTPS virtual host with a valid certificate. Configure the two zones in the enclosing http block.

```nginx
limit_req_zone $binary_remote_addr zone=guest_rate:10m rate=24r/s;
limit_conn_zone $binary_remote_addr zone=guest_conn:10m;
server {
    listen 443 ssl;
    server_name play.example.org;
    ssl_certificate /etc/letsencrypt/live/play.example.org/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/play.example.org/privkey.pem;
    location = /match {
        limit_except POST { deny all; }
        access_log off;
        client_max_body_size 2k;
        limit_req zone=guest_rate burst=16 nodelay;
        limit_conn guest_conn 12;
        proxy_read_timeout 8s;
        proxy_pass http://127.0.0.1:9000;
    }
}
```

Keep port 9000 private. In the app, choose Online and enter `https://play.example.org/match`. Set the GitHub Actions repository variable `DACHESS_SERVER` to prefill the URL in future builds. Locally, you can set the build setting of the same name. The default is blank. No public service, DNS name, or credentials ship with this source.

## Protocol and limits

- POST JSON to /match. Join with `{"name":"Falcon","ply":0}`. Store the returned private random token in memory. Join with `"variant":"standard"`, `"variant":"catalog"` or `"variant":"intelligence"`. Missing variant means catalog for legacy clients. For timed pairing include `"tempo":{"seconds":300,"increment":2}` in the join request. The server starts both banks at pairing, checks active elapsed time before accepting a move and returns remaining seconds under `clock.white` and `clock.black`. Poll once per second while waiting, or every 250ms during timed play, with `{"token":"…","ply":0}`.
- When paired, replies include the opponent alias, start ID, side (white 0, black 1) and moves missing since the supplied ply. Both clients replay legal moves from that ID. Submit a move with the same token and current ply plus `"move":{"from":12,"to":28}` for e2–e4. The Swift Move type includes optional promotion, castling rook and en passant fields.
- A move is accepted only at the current ply, on the sender's turn, and after validation by the shared engine. Old sequence numbers retrieve missed events without replaying a move twice. To resign, send `"resign":true` with the current token and ply. The server determines the resigning side, freezes time and returns `resigned` to both clients. Repeated submissions are idempotent. To leave, send `"leave":true`.
- Names are unverified, non-unique and shared with the peer. A server can see network addresses, display names and game traffic. No chat, accounts, advertising, telemetry, database or persistent ratings. Do not log bodies or tokens. Use a trusted host and a pseudonym.
- This is a small single-process service for casual games. It admits up to 512 guests. Stale sessions expire after 60 seconds of inactivity on the next request. Restarting clears all games. Suspending iOS for over a minute can disconnect a match. Use one instance per queue. Shared state and moderation controls are needed before running a large public community.
