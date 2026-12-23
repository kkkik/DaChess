# ♜ حِصن | Hisn 3.0

محرك شطرنج تقليدي مع رقعة عربية محلية. يدمج **Stockfish 19** و**PlentyChess 8.0.0** و**Reckless 0.9.0**. تظهر اقتراحات المحركات على الرقعة عند التحليل الثلاثي وتُميّز النقلة المختارة باللون الذهبي. هذا المجلد مستقل عن تطبيق DaChess على iOS.

**فاز حِصن بكش مات في النقلة `60.Rc8#`** في [المباراة السابعة من مجموعة الغامبيت](highlights/Hisn-vs-Stockfish19.pgn). كانت الافتتاحية اللاتفية المحددة مسبقًا تمنح الأبيض أفضلية. فاز الأبيض أيضًا عند عكس الألوان. إجمالي النسخة الثلاثية أمام Stockfish 19 هو فوز واحد و٢٧ تعادلًا و٨ خسارات. لم يثبت تفوّق الدمج في القوة الإجمالية.

## تشغيل الرقعة على الكمبيوتر

تحتاج Python 3.10 أو أحدث، وGit، واتصالًا بالإنترنت عند التثبيت الأول. على Linux أو macOS نفّذ الأوامر التالية.

```sh
git clone --depth 1 --branch hisn-engine https://github.com/kkkik/DaChess.git DaChess-Hisn
cd DaChess-Hisn/Hisn
python3 start.py
```

على Windows استخدم PowerShell.

```powershell
git clone --depth 1 --branch hisn-engine https://github.com/kkkik/DaChess.git DaChess-Hisn
cd DaChess-Hisn/Hisn
py -3 start.py
```

يُنشئ أمر التشغيل بيئة Python محلية وينزّل المحركات المتوافقة وجداول النهايات، ثم يفتح الرقعة في المتصفح. إذا لم تُفتح تلقائيًا، افتح العنوان المحلي الظاهر في الطرفية. للتشغيل لاحقًا كرّر الأمر الأخير فقط. اضغط Ctrl+C لإيقاف الخادم.

- تأكد من ظهور **أسماء المحركات الثلاثة** أعلى الرقعة. يحتاج الدمج إلى ثلاثة خيوط معالجة على الأقل. ظهور Stockfish وحده يعني أن المساعدين غير نشطين. وضع Solo مستقل وأضعف بكثير.
- لأطول وقت تفكير متاح اختر **دقيقة لكل نقلة** وفعّل التحليل أثناء دورك. قد يرفع ذلك استهلاك الطاقة. اختر لونك ثم اضغط **مباراة جديدة**.
- اضغط القطعة ثم المربّع المطلوب. للتبييت حرّك الملك مربعين. تظهر خيارات الترقية عند وصول البيدق إلى الصف الأخير. تحديث الصفحة ينهي المباراة الحالية.
- جرى اختبار التثبيت واللعب على Linux x86-64. تتوفر تنزيلات للمنصات المدعومة في [ملف الإصدارات](engines.json). إذا غاب ملف مناسب لجهازك، يمكن ربط محرك UCI محلي بالمسارات أدناه.

## What was measured

Every pair swapped colors from the same opening. Each side received the same time, total search threads, 96 MiB of hash and local 3–4 piece Syzygy tables. Hisn could use its own precomputed book. The other player ran the official Stockfish 19 binary at full skill. No background thinking on the opposing turn. The clock includes communication overhead. The tests ran on shared CPU hardware and some games ran concurrently.

| PGN record | Seconds + increment | Threads per side | Hisn wins | Draws | Losses |
|---|---|---:|---:|---:|---:|
| [Six openings](benchmarks/fusion.pgn) | 6 + 0.08 | 3 | 0 | 7 | 5 |
| [Second set, including the initial position](benchmarks/fusion-extra.pgn) | 6 + 0.08 | 3 | 0 | 12 | 0 |
| [Gambits](benchmarks/fusion-gambits.pgn) | 4 + 0.06 | 4 | 1 | 8 | 3 |
| **Total** | | | **1** | **27** | **8** |

The win started after **1.e4 e5 2.Nf3 f5 3.Nxe5 Qf6**. A separate Stockfish 19 check at two million nodes gave White +1.70 pawns. Hisn won as White in round 7. Stockfish won as White in round 8. The winning game contains 25 three-engine reports and no replacement of Stockfish's first choice by a challenger. Across all 36 games, 38 head-to-head comparisons changed two moves. Nothing in this sample establishes an Elo gain, a guaranteed win, or a result against a human grandmaster.

### How it works

1. Hisn generates shortest-mate tables for king and queen or rook against a bare king. Optional Syzygy tables cover three and four pieces. Where safe, Hisn filters for the best outcome and prefers the shortest distance to the next pawn move, capture or mate in won positions.
2. For fast timed play, 132 opening positions were searched offline with Stockfish 19 using roughly 1.5 million nodes per position. A separate review tool can verify alternatives from lost games. A bounded checking search can prove short mates.
3. For eligible timed requests with an estimated budget of at least 65 ms, the engines search concurrently. Votes are recorded in Stockfish, PlentyChess, Reckless order. If both helpers propose the same alternative, the anchor reports no forced win, and enough time remains, Stockfish rechecks the two candidates. Otherwise its main move stands. With fixed move time, 76% is allocated to the first search, leaving room for this check. A move can return early.
4. Default limits are up to eight CPU threads and 256 MiB total hash. Each helper gets about a quarter, at least one thread each, and the anchor gets the remainder. Splitting scarce resources can weaken the main search. Exact node, depth, mate, restricted-move and infinite analysis requests bypass the vote. The optional human-turn analysis warms the anchor's search cache for at most 30 seconds.
5. If the helpers are missing or disabled, Stockfish searches alone. If Stockfish is unavailable, Solo uses its own iterative deepening, principal variation search, quiescence, cached evaluations, positional scoring and move ordering.

## Command line and UCI

Use the virtual environment's Python from this directory. Activate with `source .venv/bin/activate` on macOS/Linux or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python hisn.py --play white --seconds 15
python hisn.py --fen "8/2p2k1p/3Q4/K7/4R3/8/8/8 w - - 0 1" --seconds 5
python hisn.py --solo --play black --seconds 2
python hisn.py
```

The last command starts UCI. Choose the environment's interpreter with the absolute path of `hisn.py` as its argument in a compatible GUI. Standard chess only. Use `setoption name Fusion value false` to direct the whole search budget to Stockfish and `setoption name OwnBook value false` to disable the repertoire. The UCI interface also supports Threads, Hash, Move Overhead, SyzygyPath and Clear Hash. No GUI-controlled pondering or MultiPV.

To supply existing binaries, set `HISN_STOCKFISH`, `HISN_PLENTYCHESS` and `HISN_RECKLESS` to their full executable paths. Otherwise use `python install.py` for Stockfish and tables, `python partners.py` for helpers and `python endings.py` for local mate tables. On compatible x86-64 machines, `python partners.py --arch avx2` explicitly requests AVX2. Use `--arch generic` for older x86-64 hardware. Keep local binaries and generated table files out of Git.

## Reproducible checks

```sh
python -m unittest discover -s tests -v
python validate.py
python clock_match.py --workers 2 --out first.pgn
python clock_match.py --extra --out second.pgn
python clock_match.py --gambits --threads 4 --seconds 4 --inc 0.06 --out third.pgn
```

Use fresh output names. Clock matches vary by scheduling and hardware. The validation script replays the recorded moves, verifies results, checks paired openings and verifies the recorded fusion choices. Draws are claimed as soon as available. Games still open after 500 plies count as unfinished.

For offline study, `python build_book.py --workers 2 --out new-book.json` rebuilds the repertoire in a separate file. `python learn.py my-games.pgn --player "Hisn 3.0"` writes local suggestions to review.json, which Hisn reads on restart. The review scans losses and verifies at most five candidate mistakes per game using two searches of 2.5 million nodes each. Only a confirmed improvement of at least 20 centipawns is retained. No background uploads or automatic online training.

### Earlier single-engine experiments

[Version 1](results.pgn) drew eight games. Before enabling fusion, version 2 recorded [seven draws and one loss against Stockfish](benchmarks/stockfish19.pgn) and [six draws and two losses against version 1](benchmarks/v1.pgn) at 100 ms per move, one thread per player and 64 MiB hash. These games are separate from the 36 above. The two-player fixed-time runner is `match.py`.

In the [300-position endgame audit](benchmarks/endgames.csv), every tested configuration preserved the tablebase outcome at a 10,000-node limit. Of 181 wins, Hisn 2 chose a minimum-distance winning conversion 181 times, Hisn 1 and stock Stockfish 113 times each, and Stockfish with the same tables 114 times. This measures distance to zeroing or mate, not playing strength. The seeded sampler in `endgame_test.py` uses the previous engine script via `--previous`. Install tables before running the audit.

## Credits

Hisn code in this directory uses [GPL-3.0-or-later](LICENSE). It uses [python-chess](https://github.com/niklasf/python-chess) for rules and UCI. The optional three- and four-piece Syzygy tables come from its checksum-pinned 1.11.2 source archive. The installers verify official releases before placing binaries locally. This Git project does not bundle the engines or their networks.

- [Stockfish 19 source and contributors](https://github.com/official-stockfish/Stockfish/tree/sf_19)
- [PlentyChess 8.0.0 by Yoshie2000](https://github.com/Yoshie2000/PlentyChess/tree/b-v8.0.0)
- [Reckless 0.9.0 by its developers](https://github.com/codedeliveryservice/Reckless/tree/v0.9.0)
