"""First-run setup for the local Arabic chessboard. Repeat to launch again."""

import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run([str(PYTHON), *args], cwd=ROOT, check=True)


if __name__ == "__main__":
    if sys.version_info < (3, 10):  # noqa: UP036
        sys.exit("Hisn requires Python 3.10 or newer")
    if not PYTHON.is_file():
        venv.create(ENV, with_pip=True)
    probe = subprocess.run(
        [str(PYTHON), "-c", "import chess; assert chess.__version__ == '1.11.2'"],
        check=False,
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    )
    if probe.returncode:
        run("-m", "pip", "install", "-r", "requirements.txt")
    suffix = ".exe" if os.name == "nt" else ""
    if not os.getenv("HISN_STOCKFISH") and not (ROOT / "bin" / ("stockfish" + suffix)).is_file():
        run("install.py")
    elif not (ROOT / "bin" / "syzygy4" / "KPvKP.rtbz").exists():
        run("tables.py")
    attempted = ROOT / "bin" / "snapshot-2f24354c.attempted"
    if (
        not os.getenv("HISN_STOCKFISH")
        and not (ROOT / "bin" / ("stockfish-dev" + suffix)).is_file()
        and not attempted.exists()
    ):
        try:
            run("install.py", "--dev")
        except subprocess.CalledProcessError:
            print("Using Stockfish 19. You can retry the snapshot with install.py --dev.")
            attempted.touch()
    if any(
        not os.getenv("HISN_" + n.upper()) and not (ROOT / "bin" / (n + suffix)).is_file()
        for n in ("reckless", "plentychess")
    ):
        run("partners.py")
    if "--five-engines" in sys.argv:
        import partners

        for name in ("viridithas", "stormphrax"):
            if not partners.executable(name).is_file():
                partners.install(name)
    if not all((ROOT / f"{name}.dtm").is_file() for name in ("krk", "kqk")):
        run("endings.py")
    if "--six" in sys.argv:
        run("six_tables.py")
    elif "--five" in sys.argv:
        run("five.py")
    try:
        run("board.py")
    except KeyboardInterrupt:
        pass
