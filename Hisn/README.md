# ♜ حِصن | Hisn 4.0

محرك شطرنج مجاني مفتوح المصدر مع رقعة عربية محلية وواجهة UCI. يجمع بين **Stockfish dev** و**PlentyChess 8.0.0** و**Reckless 0.9.0** لتحضير الافتتاحيات ومقارنة النقلات. يعتمد البحث الأساسي على Stockfish. هذا المجلد مستقل عن تطبيق DaChess على iOS.

**٤ انتصارات بكش مات، ٢٨ تعادلًا، ٤ خسارات** أمام Stockfish 19 في ٣٦ مباراة سريعة. حصد كل طرف ١٨ نقطة. تعادل الطرفان في المباراتين من وضع البداية. العينة صغيرة ومعظم المباريات بدأت من افتتاحيات محددة، فلا تثبت تفوّقًا عامًا. [شاهد الانتصارات الأربعة بصيغة PGN](highlights/Hisn-4-wins.pgn).

## التشغيل على الكمبيوتر

نزّل [ملف المشروع المضغوط](https://github.com/kkkik/DaChess/archive/refs/heads/hisn-engine.zip) وفكّه، ثم افتح الطرفية داخل مجلد `Hisn`. استخدم Python 3.10 أو أحدث مع اتصال بالإنترنت عند التشغيل الأول. نفّذ `python3 start.py` على Linux أو macOS، أو `py -3 start.py` على Windows.

للتنزيل باستخدام Git على Linux أو macOS يمكنك تشغيل الأوامر التالية.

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

- اختر **ثلاثي** لمقارنة اقتراحات المحركات، أو **كامل المعالجة** لتخصيص جميع خيوط البحث للمحرك الأساسي. يحتاج الدمج إلى ثلاثة خيوط معالجة على الأقل. ظهور Stockfish وحده يعني أن المساعدين غير نشطين. وضع Solo مستقل وأضعف بكثير.
- لأطول وقت تفكير متاح اختر **دقيقة لكل نقلة** وفعّل التحليل أثناء دورك. قد يرفع ذلك استهلاك الطاقة. اختر لونك ثم اضغط **مباراة جديدة**.
- اضغط القطعة ثم المربّع المطلوب. للتبييت حرّك الملك مربعين. تظهر خيارات الترقية عند وصول البيدق إلى الصف الأخير. اضغط **حفظ المباراة PGN** قبل تحديث الصفحة أو بدء مباراة جديدة.
- جرى اختبار التثبيت واللعب على Linux x86-64. تتوفر تنزيلات للمنصات المدعومة في [ملف الإصدارات](engines.json). إذا غاب ملف مناسب لجهازك، يمكن ربط محرك UCI محلي بالمسارات أدناه.

تحتفظ أداة التثبيت بنسخة Stockfish 19 المستقرة وتحاول إضافة نسخة التطوير التجريبية `2f24354c`. قد تنتهي صلاحية رابط نسخة التطوير. في هذه الحالة تعتمد الرقعة على النسخة المستقرة. راجع اسم المحرك الظاهر على الرقعة لمعرفة النسخة المستخدمة.

## نتائج الاختبار أمام Stockfish 19

بدأت كل مواجهة من الوضع نفسه مرتين مع تبديل الألوان. أعطينا الطرفين الوقت نفسه، وذاكرة بحث ٩٦ ميبيبايت لكل طرف، وجداول Syzygy للنهايات ذات ٣ أو ٤ قطع. استخدم حِصن وحده كتاب افتتاحيات مُعدًّا مسبقًا. استخدم Stockfish 19 إعدادات القوة الكاملة. تعطّل التفكير أثناء دور المنافس في الاختبار، واحتسبت الساعة وقت الاتصال بالمحرك. جرت بعض المباريات بالتوازي على جهاز مشترك.

| سجل المباريات | الثواني + الزيادة لكل نقلة | خيوط لكل طرف | فوز حِصن | تعادل | خسارة حِصن |
|---|---|---:|---:|---:|---:|
| [المجموعة الأولى](benchmarks/v4-main.pgn) | 6 + 0.08 | 3 | 3 | 7 | 2 |
| [الثانية وتشمل وضع البداية](benchmarks/v4-extra.pgn) | 6 + 0.08 | 3 | 0 | 11 | 1 |
| [الغامبيت](benchmarks/v4-gambits.pgn) | 4 + 0.06 | 4 | 1 | 10 | 1 |
| **المجموع** | | | **4** | **28** | **4** |

فاز حِصن بالأسود في غامبيت الملك بالنقلة `70...Qb3#` وبالأبيض في دفاع بنوني بالنقلة `55.Qf7#`. تعادل في مباراة بنوني عند عكس الألوان. في ثلاث من الافتتاحيات الأربع التي فاز بها، فاز المنافس باللون نفسه عند تبديل الطرفين.

سجّل الإصدار ٣ فوزًا واحدًا و٢٧ تعادلًا و٨ خسارات في [المجموعة الأولى](benchmarks/fusion.pgn) و[الثانية](benchmarks/fusion-extra.pgn) و[الغامبيت](benchmarks/fusion-gambits.pgn) مجتمعة. في الاختبار الجديد تغيّرت نسخة البحث وطريقة توزيع المعالجة وكتاب الافتتاحيات معًا، لذلك لا يمكن تحديد أثر كل تغيير بمفرده.

## كيف يختار النقلة

1. في مباريات الساعة، ومنها الاختبار المنشور، تتولى نسخة Stockfish التطويرية البحث بكل الخيوط المتاحة. عمل المساعدان في التحضير المسبق فقط. يُفعّل هذا المسار أيضًا عند طلب نقلات سريعة جدًا أو عند تحديد العمق أو عدد العقد أو النقلات المسموح بها.
2. يحتوي [الكتاب الأساسي](repertoire.json) على ١٣٢ وضعية. أضاف [التحليل الثلاثي](trio.json) ١٠١ وضعية تشمل مع الكتاب الأساسي ردودًا على جميع النقلات الأولى العشرين. بحث المحرك الرئيسي ١٫٥ مليون عقدة لكل وضعية جديدة وكل مساعد ٣٥٠ ألفًا. عند اتفاق المساعدين على بديل، أعاد المحرك الرئيسي المقارنة بميزانية ٢٫٤ مليون عقدة. يقتصر الكتاب عادة على النقلات ذات الميزانية المقدرة بثانية أو أقل.
3. في وضع **ثلاثي**، عند تخصيص ربع ثانية على الأقل للنقلة وتوفّر ٣ خيوط أو أكثر، تبدأ المحركات معًا. إذا اقترح المساعدان النقلة البديلة نفسها وبقي وقت كافٍ، يقارن المحرك الرئيسي بين النقلتين. تبقى الأولوية لكش مات مؤكد. عند استخدام ٨ خيوط، يأخذ المحرك الرئيسي ٦ ويحصل كل مساعد على خيط واحد.
4. يستخدم حِصن جداول خاصة بكش مات الملك بالوزير أو الرخ، وجداول Syzygy للنهايات، وبحثًا قصيرًا في سلاسل الكش. إذا تعذّر تشغيل Stockfish يستخدم وضع Solo بحثًا مستقلًا محدود القوة.

## Build the search backend

On Linux x86-64 with GNU Make and a recent GCC toolchain, run `python3 build_backend.py` to build the [pinned Stockfish source](https://github.com/official-stockfish/Stockfish/tree/2f24354ca86b97ebfad8914584080d611c80e1c5). The script verifies the source and NNUE network digests, builds for the local CPU and checks UCI startup. It refuses to overwrite an existing binary. Use `--out` for a different destination or `--archive` and `--network` for local inputs. The benchmark used the official development binary. To retry its download after setup use `python install.py --dev` in the virtual environment.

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
python clock_match.py --extra --workers 1 --out second.pgn
python clock_match.py --gambits --workers 1 --threads 4 --seconds 4 --inc 0.06 --out third.pgn
```

Use fresh output names. Clock matches vary by scheduling and hardware. The validation script replays the recorded moves, verifies results, checks paired openings and verifies the recorded fusion choices. Draws are claimed as soon as available. Games still open after 500 plies count as unfinished.

With all three engines installed, `python train_openings.py --workers 4 --out rebuilt.json` regenerates the additional positions. For offline study, `python build_book.py --workers 2 --out new-book.json` rebuilds the repertoire in a separate file. `python learn.py my-games.pgn --player "Hisn 4.0"` writes local suggestions to review.json, which Hisn reads on restart. The review scans losses and verifies at most five candidate mistakes per game using two searches of 2.5 million nodes each. Only a confirmed improvement of at least 20 centipawns is retained. No background uploads or automatic online training.

### Earlier single-engine experiments

[Version 1](results.pgn) drew eight games. Before enabling fusion, version 2 recorded [seven draws and one loss against Stockfish](benchmarks/stockfish19.pgn) and [six draws and two losses against version 1](benchmarks/v1.pgn) at 100 ms per move, one thread per player and 64 MiB hash. These games are separate from the 36 above. The two-player fixed-time runner is `match.py`.

In the [300-position endgame audit](benchmarks/endgames.csv), every tested configuration preserved the tablebase outcome at a 10,000-node limit. Of 181 wins, Hisn 2 chose a minimum-distance winning conversion 181 times, Hisn 1 and stock Stockfish 113 times each, and Stockfish with the same tables 114 times. This measures distance to zeroing or mate, not playing strength. The seeded sampler in `endgame_test.py` uses the previous engine script via `--previous`. Install tables before running the audit.

## Credits

Hisn code in this directory uses [GPL-3.0-or-later](LICENSE). It uses [python-chess](https://github.com/niklasf/python-chess) for rules and UCI. The optional three- and four-piece Syzygy tables come from its checksum-pinned 1.11.2 source archive. The installers verify official releases before placing binaries locally. This Git project does not bundle the engines or their networks.

- [Stockfish development snapshot and contributors](https://github.com/official-stockfish/Stockfish/tree/2f24354ca86b97ebfad8914584080d611c80e1c5)
- [Stockfish 19 source and contributors](https://github.com/official-stockfish/Stockfish/tree/sf_19)
- [PlentyChess 8.0.0 by Yoshie2000](https://github.com/Yoshie2000/PlentyChess/tree/b-v8.0.0)
- [Reckless 0.9.0 by its developers](https://github.com/codedeliveryservice/Reckless/tree/v0.9.0)
