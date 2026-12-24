# حِصن بياترس | Hisn 8.2 Beatrice

محرك شطرنج مجاني بواجهة UCI واحدة ورقعة عربية محلية. ينسّق بين **Stockfish dev وPlentyChess 8 وReckless 0.9 و[Viridithas 20](https://github.com/cosmobobak/viridithas/tree/v20.0.0) و[Stormphrax 8](https://github.com/Ciekce/Stormphrax/tree/v8.0.0)**. يجمع كود حِصن الاقتراحات ويختار نقلة واحدة. تعمل المحركات كعمليات مستقلة وتبقى شفراتها ورخصها في مشاريعها الأصلية.

## التشغيل والحزمة الواحدة

[نزّل المشروع](https://github.com/kkkik/DaChess/archive/refs/heads/hisn-engine.zip) وفك الضغط وافتح مجلد `Hisn`. استخدم Python 3.10 أو أحدث. اختُبر الدمج الخماسي على Linux x86-64 بمعالج متوافق مع x86-64-v3. ابدأ بالأمر التالي.

```sh
python3 start.py --five-engines
```

اختر «دمج ٥ محركات» ووقتًا كافيًا لكل نقلة. يتطلب العدد الكامل خمسة خيوط معالجة على الأقل وتوفر المحركات الخمسة. تتراجع الواجهة إلى العدد المتاح على الأجهزة الأخرى. عند غياب ملف متوافق، استخدم `HISN_VIRIDITHAS` و`HISN_STORMPHRAX` لتحديد مساري محركين محليين. على Windows استخدم `py -3` بدل `python3`، وعند دعم المعالج لـ x86-64-v3 يمكن اختيار `partners.py --arch avx2` يدويًا من البيئة الافتراضية.

بعد التثبيت أوقف الرقعة ثم أنشئ حزمة محلية بملف واحد. تتضمن كود البرنامج وقواعد الشطرنج والمحركات الخمسة المثبتة والرقعة وجداول ٣ و٤ قطع. تعمل على نظام ومعالج متوافقين مع جهاز البناء وتتطلب Python. أثناء التشغيل تُفك الملفات في مجلد مؤقت. أزل خيار `--board` لاستخدام UCI. لو أردت جداول الخمس والست قطع استخدم التشغيل العادي مع `--six`. لا يحتوي مستودع الكود على ملفات المحركات التنفيذية.

```sh
.venv/bin/python bundle.py
python3 Beatrice-8.2.pyz --board
```

## بياترس ٨٫٢ والهدف ٤٠٠٠

وسّعنا كتاب اللعب السريع من ٣٨٨ إلى **٤٧٦ وضعية**. انطلق [برنامج التحضير](prepare_branches.py) من ٣٢ خطًا افتتاحيًا وفحص أربعة ردود محتملة للخصم ببحث Stockfish 19 من ١٨٠ ألف عقدة لكل وضعية أصلية، ثم بحث Stockfish dev جوابًا بحد ٢٫٢ مليون عقدة لكل وضعية جديدة. يحتوي [ملف الإضافات](branches.json) على ٨٨ وضعية مع التقييم والعمق والنقلات المتوقّعة. يمكن إيقاف الكتاب بخيار UCI المسمّى `OwnBook`.

### اختبار اللعب السريع

[لعبت بياترس ٢٤ مباراة أمام Stockfish 19](benchmarks/8.2/trial.pgn) في ١٢ افتتاحية مع تبديل الألوان. فازت ٥ مرات بكش مات وتعادلت ١٩ مرة ولم تخسر. النتيجة ١٤٫٥ من ٢٤ نقطة، أي ٦٠٫٤٪. شاهد [مثالين بالأبيض والأسود](highlights/Beatrice-8.2.pgn) من قائمة «مباراتي» وجرّب إيجاد النقلة الأخيرة من زر «لحظة حاسمة».

لكل طرف أربع ثوانٍ مع زيادة ٦٠ ملّي ثانية لكل نقلة، وخيط واحد وذاكرة بحث ٩٦ ميبيبايت وجداول حتى خمس قطع. شغّلنا ست مباريات بالتوازي على جهاز مشترك. استخدمت بياترس وحدها كتابها، ثم تولّى Stockfish dev البحث الأساسي دون مساعدين مباشرين أو تفكير أثناء دور المنافس. استُخدم الكتاب ٨٢ مرة، مرتان منها فقط من الإضافات الجديدة. لا يمكن نسبة الانتصارات إلى تلك الإضافات أو مقارنة الأرقام مباشرة باختبار ٨٫١ المختلف.

[تقدير الأداء المشروط](benchmarks/8.2/report.json) نحو ٣٨٦٦ باستخدام مرجع Stockfish 19 البالغ ٣٧٩٣ من [CCRL Blitz بتاريخ ٢٢ ديسمبر ٢٠٢٦](https://computerchess.org.uk/404/rating_list_all.html). الفرق المحسوب `400 × log10(14.5 / 9.5)` يقارب ٧٣٫٥ نقطة. للوصول إلى تقدير ٤٠٠٠ يلزم نحو ٧٦٫٧٪ من النقاط أمام هذا المرجع، أي ١٨٫٥ نقطة على الأقل من ٢٤. هذه عيّنة محلية قصيرة بوقت مختلف عن [زمن القائمة](https://computerchess.org.uk/404/about.html)، ولا تؤكد تفوقًا دائمًا أو تصنيفًا رسميًا.

من داخل البيئة الافتراضية استخدم الأمر الأول لتدقيق النتائج، والثاني لإعادة التحضير في ملف منفصل. يشغّل الأمر الثالث تجربة جديدة بعد تثبيت جداول الخمس قطع والمحركات بالإصدارات المحددة. يختلف اللعب المحدد بالوقت بين التشغيلات.

```sh
python goal.py --goal 4000
python prepare_branches.py rebuilt.json
python trial82.py fresh82.pgn
python goal.py fresh82.pgn --goal 4000
```

## البحث السريع في ٨٫١

[فوز بياترس على Stockfish 19](highlights/Beatrice-8.1.pgn) جاء بالأبيض في الجولة ١٥ من الدفاع الصقلي، تفريع التنين. افتح قائمة «مباراتي»، واختر «بياترس 8.1 ضد Stockfish 19» ثم «لحظة حاسمة» لتجرّب إيجاد المات قبل كشف النقلة `121.Rf8#`.

يوجّه المحرك كل الخيوط إلى Stockfish dev عند طلب زمن ثابت أقل من ثانية للنقلة. يبدأ البحث المشترك عند ثانية أو أكثر إذا كان الدمج مفعّلًا والموارد كافية ولم تُحسم النقلة بالكتاب أو بفحص المات أو الجداول. أضفنا خيار ٢٨٠ ملّي ثانية للرقعة. يتيح أمر UCI `setoption name FusionMinMs value 250` استعادة الحد السابق. مباريات الساعة العادية تستخدم البحث الأساسي.

| الإصدار أمام Stockfish 19 | فوز | تعادل | خسارة | النقاط |
|---|---:|---:|---:|---:|
| [8.0.1](benchmarks/8.0.1/match.pgn) | 0 | 13 | 3 | 6.5/16 |
| [8.1](benchmarks/8.1/match.pgn) | 1 | 14 | 1 | 8/16 |

أعدنا اللعب من الافتتاحيات الثماني السابقة باللونين أمام Stockfish 19. لكل طرف خمسة خيوط و٩٦ ميبيبايت و٢٨٠ ملّي ثانية مطلوبة للنقلة وجداول حتى خمس قطع. عطّلنا الكتاب والتفكير في دور الخصم وشغّلنا أربع مباريات بالتوازي. سجّل الإصدار الجديد ٧٩٣ بحثًا بكامل الخيوط. بلغ متوسط الزمن الفعلي ٣٠٢٫٩ ملّي ثانية لبياترس و٢٩٣٫٠ للخصم مع كلفة الاتصال وجدولة العمليات. جرت السلسلتان في تشغيلين منفصلين. لا تثبت الزيادة البالغة نقطة ونصف تفوقًا ثابتًا.

[تقرير ٨٫١](benchmarks/8.1/report.json) يسجّل فرقًا صفريًا عن الخصم في العيّنة. باستخدام مرجع [CCRL Blitz](https://computerchess.org.uk/404/rating_list_all.html) أحادي الخيط بتاريخ ٢٢ ديسمبر ٢٠٢٦ نحصل على تقدير مشروط يبلغ ٣٧٩٣. تختلف الخيوط والعتاد و[زمن اللعب](https://computerchess.org.uk/404/about.html) عن القائمة. لا تدعم التجربة تصنيفًا رسميًا أو ادعاء ٤٥٤٥.

### النهايات والتحقق

أضيفت فئات `KRBvKRB` و`KRBvKRN` و`KRNvKRN`، فأصبح العدد عشر فئات من ست قطع. نفّذ `python3 start.py --six --five-engines` لتثبيتها على جهاز متوافق. تبلغ الزيادة نحو ٤٧٩ ميغابايت عند الترقية من الحزمة السابقة. [اختبار النهايات](benchmarks/8.1/rooks.csv) يقارن قرارات ٨٫١ بحد ٥٠٠ عقدة وخيط واحد وذاكرة ١٦ ميبيبايت. حافظ الإعدادان مع الجداول الجديدة وبدونها على النتيجة في ١٥٠ وضعية من ١٥٠، واختارا أقصر مسافة إلى الأخذ أو المات في ٥٢ وضعية فوز من ٥٢. توسّعت التغطية المباشرة من دون فارق في دقة هذه العينة.

للتحقق من الملفات بعد تفعيل البيئة الافتراضية، استخدم الأوامر التالية. يتطلب فحص المسافة جداول الست قطع. الأمران الأخيران يعيدان اللعب والتقييم في ملف جديد.

```sh
python strength.py --adaptive benchmarks/8.1/match.pgn
python distance.py
python -m unittest discover -s tests
python panel_match.py --adaptive --workers 4 --out fresh81.pgn
python strength.py --adaptive fresh81.pgn
```

## أرشيف ٨٫٠٫١ والدمج الخماسي

في البحث بزمن ثابت للنقلة، يوزّع حِصن خيوط البحث والذاكرة بين المشاركين. يستطيع اتفاق ٣ من ٤ مساعدين على بديل ترشيحه للفحص حتى إذا أيّد مساعد واحد اقتراح المحرك الرئيسي. يقارن البحث الأساسي البديل باختياره ضمن الوقت المتبقي ويحمي المات الرابح. يستمر دعم الكتاب التاريخي. في مباريات الساعة العادية يركّز المحرك الأساسي الموارد على بحث واحد.

**الاختبار أمام Stockfish 19** انتهى بـ ١٣ تعادلًا و٣ خسارات دون فوز، بمجموع ٦٫٥ من ١٦. لعبنا ٨ افتتاحيات باللونين مع ٢٨٠ ملّي ثانية مطلوبة للنقلة، و٥ خيوط و٩٦ ميبيبايت لكل طرف، وجداول حتى ٥ قطع، دون كتب أو تفكير في دور المنافس. شغّلنا ٤ مباريات بالتوازي على جهاز مشترك. بلغ متوسط الوقت الفعلي ٢٩٤٫٠ و٢٩٤٫٢ ملّي ثانية على الترتيب.

بلغ الفرق الوصفي −٦٥٫٩ Elo وفق `400 × log10(6.5 / 9.5)`. إذا افترضنا قيمة مرجعية ٣٧٩٣ لـ Stockfish 19 من [قائمة CCRL Blitz بتاريخ ٢٢ ديسمبر ٢٠٢٦](https://computerchess.org.uk/404/rating_list_all.html) نحصل على **٣٧٢٧ تقريبًا**. المرجع أحادي الخيط و[زمنه مختلف](https://computerchess.org.uk/404/about.html). هذا تقدير مشروط بعيّنة صغيرة. لم يثبت بلوغ ٤٥٤٥ أو تحسن الأداء على ٧٫١، فقد تغيّرت ظروف الاختبار.

[سجل المباريات](benchmarks/8.0.1/match.pgn) يوثّق ٧٤٣ قرارًا خماسيًا، منها ٥٩ مقارنة إضافية غيّرت ١٥ نقلة. أعدنا [فحص التغييرات](benchmarks/8.0.1/reviews.json) بمحرك Stockfish 19 بحد ٢٫٥ مليون عقدة لكل وضعية بين بديلين. رجّح النقلة المختارة ٩ مرات والأصلية ٤ مرات وتساوت مرتين. في الجولة ٧ فضّل `20.Qd2` على `20.Kf2` بفارق ٢٨٤ سنتيبيدق. بعد الاختبار فحصنا الاختيارات الثلاثة التي تحسنت بما لا يقل عن ٢٠ سنتيبيدق ببحث حر من ٣ ملايين عقدة باستخدام Stockfish dev. أضفنا [النقلتين المؤكدتين](consensus.json) للعب السريع. يبقى الكتاب معطّلًا في الاختبار.

### التحقق وإعادة التجربة من [نسخة ٨٫٠٫١](https://github.com/kkkik/DaChess/tree/3f1df788603475a614a950741e009490bb8fa26a/Hisn)

فعّل البيئة الافتراضية وشغّل الأوامر من داخل مجلد المحرك. يعيد الأمر الأول حساب [النتيجة](benchmarks/8.0.1/report.json) من السجلات. تحتاج إعادة المباراة إلى المحركات الخمسة وStockfish 19 وجداول الخمس قطع وخمسة خيوط على الأقل. تختلف النتائج عند تكرار البحث المحدد بالوقت.

```sh
python strength.py
python -m unittest discover -s tests
python review_panel.py
python panel_match.py --five-engines --out new.pgn --workers 4
python strength.py new.pgn
```

## أرشيف بياترس ٧٫١ ومباريات التدريب


## جرّب النقلات الحاسمة

على الرقعة، افتح قائمة «مباراتي» واختر خصمًا، ثم اضغط «لحظة حاسمة». جرّب إيجاد النقلة واضغط «التالية» لكشفها. يمكنك الرجوع إلى «مباراتي» أو اختيار «العب من هنا» لاستبدال لعبتك الحالية واللعب من الوضعية المعروضة. احفظ مباراتك أولًا إذا كنت تريد الاحتفاظ بها.

تتطابق [المباريات الثلاث المختارة للفيديو](highlights/Beatrice-7.1.pgn) مع الجولات ٩ و٢٠ و٢٥ من سجلات الخصوم أدناه. تشتمل على الساعات والنقلات الافتتاحية المحددة مسبقًا. المؤشر في الفيديو تحليل لاحق من منظور الأبيض باستخدام Stockfish 19 بحد ١١٥ ألف عقدة للوضعية.

| الخصم | لون بياترس | نقلة للتجربة | النهاية |
|---|---|---|---|
| Stockfish 19 | أبيض | `28.Rxb5` | `48.h8=Q#` |
| PlentyChess 8 | أسود | `56...Rxg1` | `68...Qg2#` |
| Reckless 0.9 | أبيض | `49.a8=Q` | `55.Rg8#` |

## نتائج اختبار ٧٫١ يوم ٢٣ ديسمبر ٢٠٢٦

| الخصم وسجل اللعب | فوز بياترس | تعادل | خسارة | نقاط بياترس |
|---|---:|---:|---:|---:|
| [Stockfish 19](benchmarks/7.1/stockfish.pgn) | 4 | 26 | 2 | 17/32 |
| [PlentyChess 8.0.0](benchmarks/7.1/plentychess.pgn) | 9 | 23 | 0 | 20.5/32 |
| [Reckless 0.9.0](benchmarks/7.1/reckless.pgn) | 7 | 25 | 0 | 19.5/32 |
| **الإجمالي** | **20** | **74** | **2** | **57/96** |

حصدت بياترس ٥٩٫٣٨٪ من النقاط. فازت ١٩ مرة بكش مات ومرة بانتهاء وقت PlentyChess في الجولة ٩. سجّلت ١٧ فوزًا بالأبيض و٣ بالأسود. أمام Stockfish 19 تحديدًا، انتهت ١٤ مواجهة مزدوجة بالتساوي وحسمت بياترس مواجهتين. فرق الأداء المرصود نحو ٢٢ نقطة Elo، مع `p = 0.50` في اختبار الإشارة ثنائي الطرف. لا تكفي العيّنة لإثبات تفوّق ثابت.

لعبت [نسخة الاختبار](https://github.com/kkkik/DaChess/tree/9bd527d9f91e6ae94a2a87638e4ef8fd8345d699/Hisn) من ١٦ وضعية متطابقة لكل خصم، مرة بكل لون. لكل طرف ٥ ثوانٍ للمباراة مع زيادة ٨٠ ملّي ثانية للنقلة وخيط معالجة واحد و٩٦ ميبيبايت لذاكرة البحث وجداول Syzygy حتى ٥ قطع. جرت ٦ مباريات بالتوازي على جهاز مشترك، مع احتساب وقت الاتصال بالعملية. أوقفنا كتاب الافتتاحيات والمساعدين والتفكير أثناء دور المنافس. استخدمت بياترس `Stockfish dev-20261223-2f24354c`. لا تعزل النتيجة أثر كود حِصن عن فرق نسخة Stockfish.

### كيف حُسب الإيلو

وصل [تقدير الأداء المحلي](benchmarks/7.1/performance.json) إلى **٣٨٤٤٫٦ Elo**. اعتمدنا أرقام [CCRL Blitz في ٢٢ ديسمبر ٢٠٢٦](https://computerchess.org.uk/404/rating_list_all.html) لخيط واحد بالترتيب أعلاه، وهي ٣٧٩٣ و٣٧٧٣ و٣٧٧٠. تجد [أداة الحساب](performance.py) قيمة R التي تجعل متوسط النتيجة المتوقعة `1 / (1 + 10^((opponent - R)/400))` يساوي ٥٧ من ٩٦. عند إعادة سحب الافتتاحيات ٢٠ ألف مرة، مع إبقاء المباريات الست لكل افتتاحية معًا، تراوح المجال الأوسط ٩٥٪ بين ٣٨١١ و٣٨٨٣.

هذا تقدير مشروط بالخصوم والافتتاحيات. لا يشمل المجال أثر اختلاف العتاد أو فرق الزمن عن [زمن القائمة البالغ دقيقتين مع ثانية إضافية](https://computerchess.org.uk/404/about.html). لا يمثّل تصنيفًا رسميًا للمحرك أو للاعب بشري، ولا يدعم ادعاء ٥٠٠٠ Elo.

## ما تغيّر في بياترس

- **خبرة الإصدارات ١ إلى ٦**. فحص [برنامج الدمج](lineage.py) ١٨٤ مباراة سابقة وحدّد ٥٢ وضعية اختلفت فيها النقلات خارج الكتب القديمة. فحص كل وضعية ببحث حر من ١٫٧ مليون عقدة ثم مقارنة بين البدائل من ١٫٨ مليون عقدة. اجتازت ٩ وضعيات الشرطين. [السجل الكامل](lineage.json) يحفظ أيضًا أسباب القرار من خلال الدرجات والخطوط والبدائل في ٤٣ وضعية استُبعدت. احتفظنا بمحركات البحث والجداول السابقة واستخدمنا سجلات الإصدارات القديمة دون تشغيل ست نسخ في وقت واحد.
- **مقارنة الاقتراحات**. في اللعب السريع يمكن استخدام نقلة تاريخية معتمدة مباشرة. إذا اختلفت اقتراحات المحركات الثلاثة في بحث أطول، يجوز ترشيح البديل التاريخي بشرط أن يدعمه مساعد حيّ. يعود القرار إلى مقارنة المحرك الأساسي ضمن الزمن المتبقي. لا تتجاوز هذه الآلية ماتًا رابحًا أعلنه البحث الأساسي.
- **حسم المات**. بعد السلسلة وسّعنا فحص المات الفوري ليشمل الترقية والكش المكتشف والتبييت والأخذ بالتجاوز. أعدنا فحص ٩٧٦٧ وضعية لعب للطرفين من السجلات. التقط الفحص كل حالات المات المباشر الـ٢١، وفي حالة واحدة اختار ماتًا آخر بالنقلة نفسها. لم نغيّر النقلات المسجّلة.
- **النهايات**. حافظت بياترس على النتيجة الصحيحة في [٣٠٠ وضعية بخمس قطع](benchmarks/7.1/five.csv) و[١٧٥ وضعية بست قطع](benchmarks/7.1/six.csv). حصل Stockfish 19 مع الجداول نفسها على النتيجة الكاملة أيضًا. هذا اختبار لنقلة واحدة من كل وضعية، بحد ٥٠٠ عقدة وخيط واحد و١٦ ميبيبايت لذاكرة البحث. تغطي حزمة الست قطع الفئات السبع المذكورة أدناه.

### تجربة البحث الثلاثي يوم ٢٤ ديسمبر ٢٠٢٦

لعبت النسخة النهائية [ست مباريات إضافية](benchmarks/7.1/panel.pgn) من وضعية واحدة في الدفاع الفرنسي بعد `9...Rc8`، مرة بكل لون ضد كل خصم. طلبنا ٣٥٠ ملّي ثانية للنقلة وخصصنا ٣ خيوط و٩٦ ميبيبايت لكل طرف وجداول حتى خمس قطع. اخترنا هذه الوضعية لاختبار سجل الإصدارات السابقة. كان الكتاب متاحًا لبياترس وحدها. لعبت النقلة التاريخية `10.h3` في كل مرة لعبت فيها بالأبيض.

انتهت المباريات الست بالتعادل، خمس منها بالتكرار وواحدة لأن القطع المتبقية لا تكفي للمات. سجّل المحرك ٢١٦ قرارًا ثلاثيًا. أعاد فحص البديل ١٥ مرة وغيّر اختياره مرتين. تَظهر الاقتراحات في تعليقات `Hisn fusion` بترتيب Stockfish وPlentyChess وReckless، ثم نمط القرار والنقلة النهائية. يقيس هذا الاختبار عمل الدمج الفعلي في وضعية محددة. استبعدناه من حساب الإيلو.

## التشغيل على الكمبيوتر

نزّل [ملف المشروع المضغوط](https://github.com/kkkik/DaChess/archive/refs/heads/hisn-engine.zip) وفكّه، ثم افتح الطرفية داخل مجلد `Hisn`. استخدم Python 3.10 أو أحدث مع اتصال بالإنترنت عند التشغيل الأول. نفّذ `python3 start.py` على Linux أو macOS، أو `py -3 start.py` على Windows.

**لتفعيل جميع الجداول المدعومة** استخدم `python3 start.py --six` أو `py -3 start.py --six` على Windows. هذا يضيف نحو ١٫٦٧ غيغابايت للجداول فوق التثبيت الأساسي. يكتفي البرنامج بتثبيت ما ينقص عند الترقية. اختر «دمج المحركات» وفعّل «حلّل أثناء دوري» لتشغيل المحركات الثلاثة أثناء التفكير في الردّ. يعرض شريط الرقعة عدد المحركات التي تحضّر الرد وعدد فئات الست قطع المثبتة.

**لتفعيل نهايات الخمس قطع** استخدم `python3 start.py --five` أو `py -3 start.py --five` على Windows. يضيف هذا الخيار نحو ٩٨٠ ميغابايت عند التثبيت الأول. يمكن استئناف التنزيل بالأمر نفسه. تحقّق من ظهور «جداول حتى ٥ قطع مفعّلة» على الرقعة. تُستخدم الملفات تلقائيًا بعد ذلك. التثبيت العادي يشمل جداول الثلاث والأربع قطع.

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

- اختر **دمج المحركات** لمقارنة اقتراحات المحركات، أو **كامل المعالجة** لتخصيص جميع خيوط البحث للمحرك الأساسي. يحتاج الدمج إلى ثلاثة خيوط معالجة على الأقل. ظهور Stockfish وحده يعني أن المساعدين غير نشطين. وضع Solo مستقل وأضعف بكثير.
- لأطول وقت تفكير متاح اختر **دقيقتين لكل نقلة** وفعّل التحليل أثناء دورك. قد يرفع ذلك استهلاك الطاقة. اختر لونك ثم اضغط **مباراة جديدة**.
- اضغط القطعة ثم المربّع المطلوب. للتبييت حرّك الملك مربعين. تظهر خيارات الترقية عند وصول البيدق إلى الصف الأخير. اضغط **حفظ المباراة PGN** قبل تحديث الصفحة أو بدء مباراة جديدة.
- جرى اختبار التثبيت واللعب على Linux x86-64. تتوفر تنزيلات للمنصات المدعومة في [ملف الإصدارات](engines.json). إذا غاب ملف مناسب لجهازك، يمكن ربط محرك UCI محلي بالمسارات أدناه.

تحتفظ أداة التثبيت بنسخة Stockfish 19 المستقرة وتحاول إضافة نسخة التطوير التجريبية `2f24354c`. قد تنتهي صلاحية رابط نسخة التطوير. في هذه الحالة تعتمد الرقعة على النسخة المستقرة. راجع اسم المحرك الظاهر على الرقعة لمعرفة النسخة المستخدمة.

## أرشيف الإصدارين ٥ و٦ أمام Stockfish 19

| إصدار حِصن وسجل المباريات | فوز | تعادل | خسارة | نقاط حِصن من ٣٢ |
|---|---:|---:|---:|---:|
| [٥٫٠](benchmarks/v5-control.pgn) | 3 | 26 | 3 | 16 |
| [٦٫٠](benchmarks/v6-trial.pgn) | 1 | 31 | 0 | 16.5 |

لعب كل إصدار ضد النسخة الرسمية Stockfish 19 من ١٦ وضعية، منها وضع البداية، مرة بالأبيض ومرة بالأسود لكل وضعية. استخدم الطرفان خيطي بحث و٩٦ ميبيبايت من ذاكرة البحث وجداول حتى خمس قطع، مع ٤ ثوانٍ للمباراة وزيادة ٠٫٠٦ ثانية للنقلة. جرت أربع مباريات بالتوازي على جهاز مشترك. بقي كتاب حِصن متاحًا له وحده. في مباريات الساعة يعمل Stockfish dev محركًا أساسيًا لحِصن، مع تعطيل المساعدين المباشرين والتفكير أثناء دور الخصم وحزمة الست قطع.

حسبت أداة `rating.py` فرقًا وصفيًا قدره نحو ١١ نقطة Elo عن Stockfish 19 في العيّنة الجديدة باستخدام `400 × log10(score / (1 − score))`، حيث تمثل `score` نسبة النقاط. تعادلت ١٥ مواجهة من أصل ١٦ عند جمع مباراتي كل وضعية، ورجحت واحدة لحِصن ٦. أعطى اختبار الإشارة ثنائي الطرف قيمة `p = 1` بعد استبعاد الأزواج المتعادلة. لا يمكن استنتاج تصنيف مطلق من ذلك. سجل الإصدار السادس انتصارات أقل وخسارات أقل من الإصدار الخامس.

### تحسينات البحث

- يبدأ المساعدان الآن التحضير مع المحرك الرئيسي أثناء دور اللاعب عند تفعيل الوضع الثلاثي. تُلغى عمليات التحضير عند رجوع الدور أو التراجع عن نقلة.
- يفحص الباحث التكتيكي نقلات هادئة يمكنها فرض المات في نقلتين، ويتحقق من جميع الردود القانونية بما فيها إمكان المطالبة بالتعادل. مثال من الاختبار `7k/1Q6/2p5/4K3/8/8/8/8 w - - 0 1` مع خط `1.Kf6 Kg8 2.Qg7#`.
- في البحث السريع يرسل حِصن للمحرك الأساسي الوضع بعد آخر نقلة بيدق أو أخذ، مع كامل التاريخ اللاحق اللازم لتكرار الوضع. عند ضيق الوقت يمكنه اختيار تعادل محفوظ بالجداول فورًا.

### اختبار نهايات الست قطع

تغطي الحزمة سبع فئات محددة من دون بيادق. تشمل رخّين مقابل رخّين، وجميع مقابلات قطعتين خفيفتين ضد قطعتين خفيفتين. القائمة الكاملة مع بصمات الملفات في [syzygy6.json](syzygy6.json). تحتاج الحزمة إلى جداول الخمس قطع كي تغطي ما بعد الأخذ.

يقارن [سجل النهايات](benchmarks/six.csv) نقلة واحدة لكل محرك من ١٧٥ وضعية مولّدة ببذرة ثابتة، منها ٣٦ فوزًا و١٣٩ تعادلًا. اخترنا ٢٥ وضعية لكل فئة مع استبعاد المواقف التي تعطي كل نقلاتها النتيجة نفسها. حد البحث ٥٠٠ عقدة مع خيط واحد وذاكرة بحث ١٦ ميبيبايت. لا يشمل الحد كلفة قراءة الجداول.

| الإعداد | نقلات حافظت على النتيجة الصحيحة من ١٧٥ |
|---|---:|
| حِصن ٦ مع حزمة الست قطع | 175 |
| حِصن ٥ حتى خمس قطع | 172 |
| Stockfish 19 مع حزمة الست قطع | 175 |
| Stockfish 19 حتى خمس قطع | 169 |

## اختبار الإصدار الخامس السابق

**تقدّم حِصن ٥ على Stockfish 19 بنتيجة ١٣٫٥ مقابل ١٠٫٥** في [٢٤ مباراة سريعة](benchmarks/v5-fresh.pgn). حقق [٥ انتصارات بكش مات](highlights/Hisn-5-wins.pgn) و١٧ تعادلًا وخسارتين. فاز بالأبيض فقط. هذه نتيجة عيّنة صغيرة من افتتاحيات محددة، ولا تثبت تفوّقًا عامًا.

بدأت كل مباراتين من الوضع نفسه مع تبادل الألوان. اخترنا ١٢ افتتاحية جديدة خارج كتاب حِصن، ولم يسجل المحرك أي نقلة من الكتاب أثناء هذه المباريات. استخدم الطرفان ٤ ثوانٍ للمباراة مع زيادة ٠٫٠٦ ثانية لكل نقلة، وخيطي بحث، وذاكرة بحث ٩٦ ميبيبايت وجداول Syzygy حتى ٥ قطع. جرت أربع مباريات بالتوازي على جهاز مشترك. استُخدمت نسخة Stockfish التطويرية للبحث الأساسي في حِصن. توقّف التحليل أثناء دور الخصم والاقتراع المباشر بين المحركات.

| لون حِصن | فوز | تعادل | خسارة | نقاط حِصن |
|---|---:|---:|---:|---:|
| الأبيض | 5 | 7 | 0 | 8.5 |
| الأسود | 0 | 10 | 2 | 5 |
| المجموع | 5 | 17 | 2 | 13.5 |

في ثلاث من الافتتاحيات التي فاز بها حِصن بالأبيض تعادل بالأسود. وفي اثنتين فاز الأبيض مع المحركين. تختلف عينة الإصدار الرابع وإعداداتها عن هذه العينة، لذلك لا تصلح مقارنة النقاط وحدها لتقدير التحسن بين الإصدارين.

### اختبار مستقل للنهايات

اختبرنا نقلة واحدة من كل وضعية في عيّنة ثابتة من ٣٠٠ نهاية بخمس قطع، منها ١٨٤ وضعية فوز و١١٦ تعادلًا. الجدول يبيّن عدد المرات التي حافظت فيها النقلة على النتيجة الصحيحة وفق جداول النهايات. استخدمنا خيطًا واحدًا وذاكرة بحث ١٦ ميبيبايت. حد العقد يقيّد البحث، وتبقى قراءة الجداول متاحة للمحركات المزوّدة بها.

| الإعداد | ٥٠٠ عقدة | ١٠ آلاف عقدة |
|---|---:|---:|
| حِصن ٥ بجداول ٥ قطع | 300 | 300 |
| حِصن ٤ بجداول ٤ قطع | 297 | 300 |
| Stockfish 19 بجداول ٥ قطع | 300 | 300 |
| Stockfish 19 بلا جداول | 299 | 300 |
| Stockfish dev بلا جداول | 296 | 300 |

[سجل ٥٠٠ عقدة](benchmarks/five-500.csv) · [حِصن ٤](benchmarks/five-prior-500.csv) · [سجل ١٠ آلاف عقدة](benchmarks/five.csv) · [حِصن ٤](benchmarks/five-prior.csv)

### نتائج الإصدار الرابع أمام Stockfish 19

تعادل الإصدار الرابع في مجموع النقاط ١٨ مقابل ١٨. [انتصارات الإصدار الرابع](highlights/Hisn-4-wins.pgn).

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

1. في مباريات الساعة تتولى نسخة Stockfish التطويرية البحث بكل الخيوط المتاحة. يُفعّل هذا المسار أيضًا عند طلب نقلات سريعة جدًا أو عند تحديد العمق أو عدد العقد أو النقلات المسموح بها.
2. يحتوي [الكتاب الأساسي](repertoire.json) على ١٣٢ وضعية. أضاف [التحليل الثلاثي](trio.json) ١٠١ وضعية تشمل مع الكتاب الأساسي ردودًا على جميع النقلات الأولى العشرين. بحث المحرك الرئيسي ١٫٥ مليون عقدة لكل وضعية جديدة وكل مساعد ٣٥٠ ألفًا. عند اتفاق المساعدين على بديل، أعاد المحرك الرئيسي المقارنة بميزانية ٢٫٤ مليون عقدة. يقتصر الكتاب عادة على النقلات ذات الميزانية المقدرة بثانية أو أقل.
   أضفنا في الإصدار الخامس [١٤٢ وضعية متابعة](continuations.json) من تحليل ٣٢ خطًا باللونين، مع بحث بمليوني عقدة لكل وضعية جديدة. راجعنا الخسارات الأربع للإصدار السابق، واحتفظنا [ببديل واحد](defense.json) اجتاز فحصين منفصلين. يبقى الموقف غير مريح بعد التعديل.
3. في وضع **ثلاثي** عند توفر مساعدَين فقط، عند تخصيص ربع ثانية على الأقل للنقلة وتوفّر ٣ خيوط أو أكثر، تبدأ المحركات معًا. إذا اقترح المساعدان النقلة البديلة نفسها وبقي وقت كافٍ، يقارن المحرك الرئيسي بين النقلتين. تبقى الأولوية لكش مات مؤكد. عند استخدام ٨ خيوط، يأخذ المحرك الرئيسي ٦ ويحصل كل مساعد على خيط واحد.
4. يستخدم حِصن جداول خاصة بكش مات الملك بالوزير أو الرخ، وجداول Syzygy للنهايات، وبحثًا قصيرًا في سلاسل الكش. إذا تعذّر تشغيل Stockfish يستخدم وضع Solo بحثًا مستقلًا محدود القوة.

5. في الرقعة المحلية، يحلّل حِصن الرد على نقلتك المتوقعة خلال دورك لمدة تصل إلى ٣٠ ثانية إذا كان الخيار مفعّلًا. تبقى الرقعة الفعلية كما هي ويُحسب الرد على النقلة التي تلعبها بالفعل. في مباريات الساعة يلعب الرد القانوني الوحيد فورًا.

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

## Verify Beatrice 7.1

Run from this directory with the virtual environment activated. Replaying the PGN files and computing the estimate only requires the Python dependencies. The engine tournament requires all three engine families, the pinned Stockfish dev build and the five-piece tables. To repeat the clock test with the same search logic, run the two commands involving the my-series folder from [the test build](https://github.com/kkkik/DaChess/tree/9bd527d9f91e6ae94a2a87638e4ef8fd8345d699/Hisn). Time-limited play varies across runs. Choose fresh output names.

```sh
python performance.py
python rating.py benchmarks/7.1/stockfish.pgn
python lineage.py --workers 4 --out rebuilt-lineage.json
python series.py --workers 6 --out my-series
python performance.py my-series
python panel_match.py --out my-panel.pgn
python audit_five.py --verify benchmarks/7.1/five.csv
python audit_six.py --verify benchmarks/7.1/six.csv
```

The live panel and its replay tests require the current release. The final command requires all seven extra six-piece classes. The PGN verifier checks engine identities, controls, move legality, recorded clocks, paired openings and results. For the single flag, the final overrun itself was not recorded, so validation uses the declared timeout and checks the side to move and material.

## Earlier version 6 protocol

To repeat the original comparison, use [the version 6 checkout](https://github.com/kkkik/DaChess/tree/6f3b6a1f61aeedc0d46821fde90ff86d57f6caab/Hisn). Running the commands from this release instead compares Beatrice against the earlier baseline.

Install the [version 5 code](https://github.com/kkkik/DaChess/tree/262f640ad054b460fa7188089b6a925b12642bb5/Hisn) separately with its five-piece tables and the same pinned development engine. Replace `/path/to/v5/hisn.py` with its script path. Run from this folder inside the virtual environment. Use new output paths for each run.

```sh
python six_tables.py
python parallel_suite.py --previous /path/to/v5/hisn.py --out baseline.pgn
python parallel_suite.py --out candidate.pgn
python rating.py baseline.pgn candidate.pgn
python audit_six.py --previous /path/to/v5/hisn.py --out new-six.csv
python audit_six.py --verify benchmarks/six.csv
```

The clock suite caps both engines at five pieces. The six-piece audit loads the additional files directly for Hisn 6 and supplies both directories to its matching Stockfish 19 reference. The random sample takes time to generate because most two-knights versus two-knights positions do not distinguish moves. Published games can be replayed with `python validate.py`.

## Additional checks

```sh
python -m unittest discover -s tests -v
python five.py
python validate.py
python clock_match.py --fresh --workers 4 --threads 2 --seconds 4 --inc 0.06 --out fresh.pgn
python audit_five.py --nodes 500 --out audit500.csv
python audit_five.py --nodes 10000 --out audit10000.csv
python extend_book.py --workers 6 --out expanded.json
python clock_match.py --workers 2 --out first.pgn
python clock_match.py --extra --workers 1 --out second.pgn
python clock_match.py --gambits --workers 1 --threads 4 --seconds 4 --inc 0.06 --out third.pgn
```

Use fresh output names. For the comparison, install [Hisn 4.0](https://github.com/kkkik/DaChess/tree/d12ac52595022976340df02dc0c324253c408af9/Hisn) separately with the same dev build and just its original three- and four-piece tables. Run `python compare_four.py --previous /path/to/v4/hisn.py --nodes 500 --out prior500.csv` and repeat with 10000 nodes and another output path. The last three clock commands replay earlier opening sets with the current engine. Clock matches vary by scheduling and hardware. The validation script replays the recorded moves, verifies results, checks paired openings and verifies the recorded fusion choices. Draws are claimed as soon as available. Games still open after 500 plies count as unfinished.

With all three engines installed, `python train_openings.py --workers 4 --out rebuilt.json` regenerates the additional positions. For offline study, `python build_book.py --workers 2 --out new-book.json` rebuilds the repertoire in a separate file. `python learn.py my-games.pgn --player "Hisn 8.1 Beatrice"` writes local suggestions to review.json, which Hisn reads on restart. The review scans losses and verifies at most five candidate mistakes per game using two searches of 2.5 million nodes each. Only a confirmed improvement of at least 20 centipawns is retained. No background uploads or automatic online training.

### Earlier single-engine experiments

[Version 1](results.pgn) drew eight games. Before enabling fusion, version 2 recorded [seven draws and one loss against Stockfish](benchmarks/stockfish19.pgn) and [six draws and two losses against version 1](benchmarks/v1.pgn) at 100 ms per move, one thread per player and 64 MiB hash. These games are separate from the newer clock matches. The two-player fixed-time runner is `match.py`.

In the [300-position endgame audit](benchmarks/endgames.csv), every tested configuration preserved the tablebase outcome at a 10,000-node limit. Of 181 wins, Hisn 2 chose a minimum-distance winning conversion 181 times, Hisn 1 and stock Stockfish 113 times each, and Stockfish with the same tables 114 times. This measures distance to zeroing or mate, not playing strength. The seeded sampler in `endgame_test.py` uses the previous engine script via `--previous`. Install tables before running the audit.

## Credits

Hisn code in this directory uses [GPL-3.0-or-later](LICENSE). It uses [python-chess](https://github.com/niklasf/python-chess) for rules and UCI. The five-piece and selected six-piece files are fetched on request from the [Lichess tablebase mirror](https://tablebase.lichess.ovh/tables/standard/) using its [SHA-256 list](https://tablebase.lichess.ovh/tables/standard/sha256). The three- and four-piece Syzygy tables come from its checksum-pinned 1.11.2 source archive. The installers verify official releases before placing binaries locally. This Git project does not bundle the engines or their networks.

- [Stockfish development snapshot and contributors](https://github.com/official-stockfish/Stockfish/tree/2f24354ca86b97ebfad8914584080d611c80e1c5)
- [Stockfish 19 source and contributors](https://github.com/official-stockfish/Stockfish/tree/sf_19)
- [PlentyChess 8.0.0 by Yoshie2000](https://github.com/Yoshie2000/PlentyChess/tree/b-v8.0.0)
- [Reckless 0.9.0 by its developers](https://github.com/codedeliveryservice/Reckless/tree/v0.9.0)
