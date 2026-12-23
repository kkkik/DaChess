# ♜ حِصن | Hisn 1.0

محرك هجين للشطرنج التقليدي مع رقعة عربية تعمل محليًا على الكمبيوتر. يتولّى **Stockfish 19** البحث الأساسي بأقصى مستوى مهارة. يملك حِصن بحثًا مستقلًا عن المات بالكش المتواصل، ومولّد جداول لنهايات الملك مع الوزير أو الرخ ضد ملك وحيد. المجلد مستقل عن تطبيق DaChess على iOS.

**نتيجة التجربة** تعادل حِصن مع Stockfish 19 في المباريات الثماني. الاختبار قصير، ولا يثبت تفوّق حِصن أو استحالة هزيمته. [راجع النقلات كاملةً](results.pgn).

## شغّل الرقعة

تحتاج إلى Python 3.10 أو أحدث وGit واتصال بالإنترنت للتثبيت الأول. على macOS أو Linux نفّذ الأوامر التالية في الطرفية.

```sh
git clone --depth 1 --branch hisn-engine https://github.com/kkkik/DaChess.git DaChess-Hisn
cd DaChess-Hisn/Hisn
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python install.py
.venv/bin/python endings.py
.venv/bin/python board.py
```

على Windows استخدم PowerShell.

```powershell
git clone --depth 1 --branch hisn-engine https://github.com/kkkik/DaChess.git DaChess-Hisn
cd DaChess-Hisn/Hisn
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe install.py
.venv\Scripts\python.exe endings.py
.venv\Scripts\python.exe board.py
```

تفتح الرقعة في متصفح الكمبيوتر. إذا لم تفتح تلقائيًا، افتح العنوان المحلي المطبوع في الطرفية. اختر لونك واضغط **مباراة جديدة**، ثم اضغط على القطعة والمربّع المطلوب. لأصعب تحدٍّ متاح على الرقعة اختر **٣٠ ثانية لكل نقلة**. للتبييت حرّك الملك مربعين. تظهر خيارات الترقية عند وصول البيدق إلى الصف الأخير.

تأكد من ظهور **Hisn 1.0 + Stockfish 19** أعلى الصفحة. ظهور **Solo** يعني أن البحث الأساسي غير متاح وأن الخصم أضعف بكثير. كرر الأمر الأخير فقط عند اللعب لاحقًا. لإيقاف الخادم اضغط Ctrl+C. تُحفظ المباراة في الصفحة فقط، ويبدأ التحديث مباراة جديدة.

## Engine commands

Run these from this folder with the virtual environment activated. Use `source .venv/bin/activate` on macOS/Linux or `.\.venv\Scripts\Activate.ps1` on Windows.

```sh
python hisn.py --play white --seconds 15
python hisn.py --fen "8/2p2k1p/3Q4/K7/4R3/8/8/8 w - - 0 1" --seconds 5
python hisn.py --solo --play black --seconds 2
python hisn.py
```

The last command starts UCI on standard input and output. In a chess GUI, choose the virtual environment's Python interpreter and pass the absolute path to `hisn.py` as the argument. Standard chess only. Supports FEN, move history, restricted root moves, depth, nodes, clocks, increments, fixed time, infinite analysis and stop. No pondering or MultiPV. Example session input, waiting for each reply before continuing.

```text
uci
isready
ucinewgame
position startpos moves e2e4 c7c5
go movetime 5000
```

Wait for `bestmove` before sending `quit`. Configure Threads, Hash in MiB, Move Overhead in ms and an optional local SyzygyPath via UCI. The default uses up to four threads and 128 MiB of hash. To use an existing Stockfish executable, set `HISN_STOCKFISH` to its full path before launching. Otherwise Hisn tries the local bin directory, PATH and /usr/games/stockfish.

## How a move is chosen

1. **Exact endings.** `endings.py` generates two 512 KiB tables by reverse breadth-first search from checkmates. A winning side minimizes distance to mate, while the defender maximizes survival or takes a draw. The maximum winning distances are 20 plies for KQK and 32 for KRK. Checksums protect both tables. Missing tables, repetition concerns or proximity to the fifty-move limit can send the position to general search.
2. **Tactical proof.** The independent search tests continuous checks up to five plies and requires a winning continuation against every defense. It can miss quiet moves and longer mates. The time slice is capped at 25 ms and 2.5% of the estimated move budget. Fixed-node searches skip this step. Infinite analysis goes directly to the search backend.
3. **Main search.** Stockfish runs as a separate local UCI process with Skill Level 20 and UCI_LimitStrength disabled. Elapsed preprocessing time is deducted from timed requests. Hisn can introduce overhead, especially at very short time controls.
4. **Solo.** Without Stockfish, Hisn uses its own iterative deepening, alpha-beta negamax, capture ordering and bounded quiescence with a material, mobility and positional evaluation. The Solo mode has no measured Elo.

## Reproduce the tests

```sh
python -m unittest discover -s tests -v
python match.py --ms 100 --pairs 4 --out replay.pgn
```

Install Stockfish and generate both tables first to include all tests. The match command requires a fresh output filename. [Recorded games](results.pgn) used Linux x86-64, Stockfish 19 on both sides, one search thread each, 64 MiB hash, 25 ms Move Overhead, 100 ms requested per move, and four fixed openings with reversed colors. The runner records elapsed time without adjudicating clock forfeits. It claims available draws and reports any game still open at 500 plies as unfinished.

| Opening | Hisn as White | Hisn as Black |
| --- | --- | --- |
| Sicilian Najdorf | ½–½ | ½–½ |
| Nimzo-Indian | ½–½ | ½–½ |
| Ruy Lopez | ½–½ | ½–½ |
| Semi-Slav | ½–½ | ½–½ |

These games are a small integration test. Both players share the same main search engine. None reached a KQK or KRK ending. The table generator and longest lines are exercised separately. Results can vary with CPU and timing. No game was played against Magnus Carlsen.

## Source and credits

Hisn code in this directory is released under [GPL-3.0-or-later](LICENSE). [python-chess](https://github.com/niklasf/python-chess) provides move legality, game records and UCI communication. [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) is by the Stockfish developers. The installer downloads an official archive, verifies its SHA-256 digest and installs only the executable locally. The repository contains no Stockfish binary or neural network. See [the corresponding Stockfish source](https://github.com/official-stockfish/Stockfish/tree/sf_19) and [authors](https://github.com/official-stockfish/Stockfish/blob/sf_19/AUTHORS).
