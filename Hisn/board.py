"""Serve one private game board on loopback. No external services or assets."""

import datetime
import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

import chess
import chess.engine
import chess.pgn

from hisn import ROOT, Hisn, position


def state(engine, request):
    moves = request["moves"]
    if not isinstance(moves, list) or len(moves) > 1200:
        raise ValueError("Invalid move list")
    b = position(["startpos", "moves", *moves])
    seconds = float(request["seconds"])
    if seconds not in (0.28, 1, 5, 15, 30, 60, 120):
        raise ValueError("Invalid time")
    engine.cancel_reply()
    multi = request.get("fusion", True)
    human = request.get("human", "w")
    if type(multi) is not bool or human not in ("w", "b"):
        raise ValueError("Invalid game settings")
    if engine.sf and engine.panel.enabled != multi:
        engine.panel.configure("Fusion", str(multi))
    info = {
        "tables": engine.coverage,
        "six": engine.six_count,
        "can_fuse": bool(engine.sf and len(engine.panel.helpers) >= 2),
        "threads": engine.panel.threads,
        "team": ["Stockfish", *[h.id["name"].split()[0] for h in engine.panel.helpers]],
    }
    if request.get("export") is True:
        game = chess.pgn.Game.from_board(b)
        name = engine.name()
        game.headers.update(
            Event="Hisn local game",
            Site="Local",
            Date=datetime.date.today().strftime("%Y.%m.%d"),
            White="Player" if human == "w" else name,
            Black=name if human == "w" else "Player",
            Result=b.result(claim_draw=True),
        )
        return {"pgn": str(game) + "\n"}
    if request.get("think") and not b.is_game_over(claim_draw=True):

        def report(line):
            if line.startswith("info depth"):
                info["depth"] = int(line.split()[2])
            elif line.startswith("info string Hisn full threads"):
                info["source"] = "بحث سريع بكل الخيوط"
            elif line.startswith("info string Hisn fusion"):
                info["source"] = "مقارنة مباشرة" if "verified" in line else "تحليل مشترك"
                if len(line.split()) == 6 + len(info["team"]):
                    info["votes"] = line.split()[4:-2]
            elif line.startswith("info string Hisn lineage"):
                info["source"] = "مراجعة الإصدارات السابقة"
                info["depth"] = int(line.split()[-1])
            elif line.startswith("info string Hisn review"):
                info["source"] = "نقلة من مراجعة سابقة"
                info["depth"] = int(line.split()[-1])
            elif line.startswith("info string Hisn opening book"):
                info["source"] = "افتتاحية مدروسة"
                info["depth"] = int(line.split()[-1])
            elif line.startswith(("info string Hisn Syzygy", "info string Hisn exact")):
                info["source"] = "جدول النهايات"
            elif line.startswith("info string Hisn forced"):
                info["source"] = "مات إجباري"

        move = engine.choose(b, chess.engine.Limit(time=seconds), None, report)
        if "source" not in info and engine.sf:
            info["source"] = "بحث رئيسي"
        b.push(move)
        if request.get("prepare") is True:
            engine.prepare_reply(b, seconds)
            if engine.background:
                info["preparing"] = 1 + len(engine.panel.active)
    history = b.root()
    san = []
    for move in b.move_stack:
        san.append(history.san(move))
        history.push(move)
    return dict(
        engine=engine.name(),
        turn="w" if b.turn else "b",
        pieces={chess.square_name(k): v.symbol() for k, v in b.piece_map().items()},
        legal=[m.uci() for m in b.legal_moves],
        moves=[m.uci() for m in b.move_stack],
        san=san,
        result=b.result(claim_draw=True),
        check=b.is_check(),
        **info,
    )


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != self.server.host:
            return self.send_error(404)
        self.reply(self.server.page, "text/html")

    def do_POST(self):
        if (
            self.path != "/game"
            or self.headers.get("Host") != self.server.host
            or self.headers.get("X-Hisn") != self.server.token
        ):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16000:
                raise ValueError()
            request = json.loads(self.rfile.read(size))
            result = state(self.server.engine, request)
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.send_error(400)
        self.reply(json.dumps(result).encode(), "application/json")

    def log_message(self, *args):
        pass


def highlights(name="Beatrice-7.1.pgn"):
    """Only UCI moves are embedded in the page, never comments or PGN tags."""
    with (ROOT / "highlights" / name).open(encoding="utf-8") as stream:
        games = []
        while game := chess.pgn.read_game(stream):
            if game.errors or not game.end().board().is_checkmate():
                raise ValueError("Invalid replay")
            games.append([m.uci() for m in game.mainline_moves()])
        return games


def serve(engine):
    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.engine = engine
    server.host = f"127.0.0.1:{server.server_port}"
    server.token = secrets.token_hex(24)
    server.page = (
        (ROOT / "board.html")
        .read_text(encoding="utf-8")
        .replace("__TOKEN__", server.token)
        .replace("__PIECES__", (ROOT / "pieces.svg").read_text(encoding="utf-8"))
        .replace(
            "__GAMES__",
            json.dumps(
                highlights() + highlights("Beatrice-8.1.pgn") + highlights("Beatrice-8.2.pgn")
            ),
        )
        .encode()
    )
    return server


if __name__ == "__main__":
    engine = Hisn()
    try:
        with serve(engine) as server:
            url = "http://" + server.host + "/"
            print(engine.name(), url, flush=True)
            webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        engine.close()
