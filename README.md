# Dachess · Chess1048

An iPhone and iPad chess game in Swift and SwiftUI, for iOS 17+. The app appears as **Dachess**. The project, scheme, target and archive use **Chess1048**.

## Dachess 2.0

The home screen pairs a crystal knight with illustrated rivals. Pick a bot portrait, tap its Elo to adjust strength, and open the clock beside Play now. The nine presets combine the optional rules independently of the opening. For standard chess select Classic and opening #518.

The match screen puts a scrolling move strip above the board, with an avatar, capture tray, material estimate and clock for each side. The tray and move strip stay hidden for active fog games. Use the glass toolbar to flip the board, read the guide or change its appearance. Checkmate marks the winning king. Offline players can replay the same opening after the result.

## بالعربية

- أدخل اسم عرض مستعارًا بلا حساب. بدّل بين العربية والإنجليزية من الشريط العلوي. تتبع القوائم اتجاه اللغة وتظل إحداثيات الشطرنج ثابتة.
- اختر بوتًا من ١٤ خصمًا، منهم القط والأرنب وStockcat وBobbyFischer، أو حدّد قوة تقريبية بين ٢٠٠ و٢٦٠٠. يبدأ تقييمك المحلي من ١٠٠٠. لا تُحتسب إلا مباريات البوت المكتملة.
- اضغط الساعة بجانب «العب الآن» لاختيار ١٠ أو ٣٠ ثانية أو ١ أو ٣ أو ٥ أو ١٠ أو ١٥ أو ٣٠ دقيقة أو بلا وقت. يتيح الوقت المخصص تحديد الدقائق والثواني وزيادة لكل نقلة.
- اختر اللعب المحلي لشخصين على الجهاز نفسه. تبقى الرقعة ثابتة في اللعب المؤقت ما لم يُفعّل الضباب أو الوهم. يظهر حاجز للخصوصية في اللعب بلا وقت أو عند إخفاء المعلومات. يُسمح بالتراجع عن آخر نقلة مرة واحدة في التدريب فقط.
- من المظاهر اختر واحدًا من ٢٠ مظهر رقعة و٦ خامات للقطع، أو اختر ألوانًا خاصة. اختر صورة اللاعب من ١٦ صورة بالضغط على اسم العرض.
- للعب مع شخص آخر عبر الإنترنت، استخدما عنوان HTTPS نفسه لخادم المطابقة المرفق. [إعداد الخادم](Server/README.md). لا يوجد خادم عام مُفعّل تلقائيًا.
- اختر بداية عشوائية أو يومية أو رقمًا من ٠ إلى ١٠٤٧. الوضعية ٥١٨ تقليدية. حرّك الملك إلى الرخ للتبييت. فعّل «فوضى شاملة» لتجربة جميع القواعد. افتح رمز الكتاب لشرح القواعد وشجرة الدمج بالعربية.
- من رمز الألوان اختر مظهرًا أو عدّل الألوان واحفظها. يمكن استيراد وتصدير ملفات JSON من تطبيق الملفات.
- على Mac نفّذ أوامر Xcode أدناه. بعد رفع المشروع إلى GitHub افتح Actions ونزّل ملف Chess1048-unsigned. ملف IPA غير موقّع ويحتاج إلى توقيع وملف توفير مناسب قبل تثبيته على iPhone عادي.

## Run on a Mac

Use Xcode 15 or newer with Swift 5.9+, the iOS 17 SDK or newer, and Homebrew. Xcode 26 with the iOS 26 SDK enables the native Liquid Glass path. Earlier SDKs and systems use translucent SwiftUI materials, gradients and rounded panels. There are no third-party iOS packages.

```sh
brew install xcodegen
xcodegen generate
open Chess1048.xcodeproj
```

Select **Chess1048**, pick an iOS 17+ simulator and press ⌘R. For a physical device choose your Apple development team in Signing & Capabilities and change the bundle ID to one you control in project.yml. The generated project and Info.plist are disposable. Edit project.yml for durable settings. Package.swift builds the portable engine and tests.

## Play

Use a nickname of 1–20 characters. Letters, digits, spaces, hyphens and underscores are supported. The app keeps one offline save, preferences and the personal rating on the device. Starting another offline game replaces that save after confirmation. There is no timeline.

| Mode | Rules and progress |
| --- | --- |
| Bots | White against one of 14 AI profiles. Choose a preset or enter an exact target from 200–2600. |
| Local | Timed games share a fixed board unless fog or ghosts require a private handoff. Practice permits one undo including clock restoration. |
| Online | Two guests in a shared HTTPS queue. Random color and ID, base Chess1048 rules, unrated. A second player and deployed [match service](Server/README.md) are required. |

Tap a piece and its destination or drag it. Select a king then the eligible rook to castle, including positions where a piece already occupies its final square. White finishes with king/rook on c1/d1 or g1/f1, mirrored for Black. The engine handles pins, en passant, four promotion choices, check, checkmate and stalemate. Repetition at three occurrences and 100 quiet plies are automatic draws. Insufficient-material detection is conservative with modifiers. The log includes captures, merges, promotions and void losses.

### Clocks

Choose 10s, 30s, 1m, 3m, 5m, 10m, 15m, 30m, untimed, or 0–180 minutes plus 0–59 seconds (minimum 1s). Add 0–60 seconds per completed move. Each side starts with the full duration. The clock starts immediately, displays tenths below ten seconds, and expires when the active bank reaches zero. A flag awards the opponent a win. Bot strength is time-budgeted in short games.

Elapsed time counts in sheets and background, and while away from an offline timed save. Returning rechecks the saved deadline. In private local handoffs the new clock starts on reveal. Online time is enforced by the server, with clients displaying interpolated estimates between replies. Queue partners need matching base time and increment. Short online clocks are sensitive to network delay.

### 1,048 starts

- **#0–#959** use Scharnagl numbering. Place the two bishops on different color complexes, fill the queen slot, choose two knight slots lexicographically and fill R–K–R. #518 is orthodox.
- **#960–#1047** use the orthodox base. For n = ID − 960, the quotient n / 8 picks one of 11 pawn patterns. White's b and g pawns start on rank 3. Patterns 0–8 independently place d and e on ranks 2, 3 or 4 using the remainder and quotient by 3. Patterns 9 and 10 advance b or g one more rank instead. The remainder n % 8 selects no outpost, Nc3, Nf3, both knights, Bh3, Ba3, both bishops, or Nc3 with Bh3. Black mirrors across the ranks. Only displaced pieces are flagged moved. Neither side begins in check.
- Random samples all IDs uniformly. Daily uses the UTC day number since 1970 multiplied by 619 modulo 1048. Each ID occurs once per cycle. Specific ID shows a preview of White’s formation.

### Rule switches

**Full Chaos** enables every switch. With all switches off, the chosen Chess1048 position follows Chess960 move rules.

**Piece fusion · دمج القطع** consumes one move. Either piece may initiate if its motion can reach the ally. Pawns merge one step forward or diagonally. A glowing target previews the result. The merged piece inherits average loyalty and counts as moved.

| Ingredients | Result | Movement |
| --- | --- | --- |
| Pawn + Pawn | Bishop · فيل (B) | Diagonal slider |
| Pawn + Knight | Vanguard · الطليعة (V) | Knight plus a single pawn step or diagonal capture |
| Bishop + Knight | Archbishop · رئيس الأساقفة (A) | Bishop and knight |
| Rook + Knight | Chancellor · المستشار (C) | Rook and knight |
| Rook + Bishop | Queen · وزير (Q) | Rook and bishop |
| Queen + Pawn | Empress · الإمبراطورة (E) | Queen, plus a knight leap that locks for the next two friendly turns |

**Entropy · الانهيار** counts each distinct square departed or landed on once per move, including the rook during castling. Initial occupation is free. One use shows a crack, two show orange fractures, three create a permanent void. A third landing consumes the arriving piece. A king cannot fall, and castling requires both landing squares to survive. Only knight-style leaps can cross voids.

**Rebels · التمرّد** start at 100 loyalty. At the end of a friendly turn an attacked, undefended piece loses 15. Adjacent friends lose 10 if a captured pawn's attacker survives the reply. Consecutive moves of the same queen cost idle teammates 12. Defense restores 5. A capturer and teammates covering its destination gain up to 10. A zero-loyalty piece refuses the next friendly turn and returns at 30 before that turn's evaluation.

**Bluff and fog · الخداع والضباب** have independent switches. Fog reveals friendly pieces, controlled squares, legal destinations and king neighbors. The log is hidden during fog games. Before each fourth own move, choose Ghost, a non-king and a marked empty destination. The copy does not block or attack. A capture probe dissolves it without spending a move. Occupation or verification by an opponent's attack after a move also dissolves it.

**Cooldown · الإرهاق** rests the moving piece for one friendly turn. Both castling pieces rest. When in check, tired defenders become available only if no ready legal reply exists. Fatigue and refusal affect voluntary movement. Pieces continue to guard their squares.

## Bots and Elo

Rabbit, Cat, Panda, Fox, Turtle, Octopus, Owl, Wolf, Falcon, Cheetah, Orbit, BobbyFischer, Dragon and Stockcat use one native engine with different preferences. The names identify presets. There is no Stockfish dependency or historical player simulation. The engine uses iterative deepening, alpha-beta negamax, capture ordering and evaluation of material, mobility, centralization, fusion, fatigue, loyalty and collapse. Under fog it searches a masked position with visible ghosts represented as pieces. The rules engine always validates the final move.

The editable number controls depth (1–4 plies), time budget and error distribution. **Bot Elo is an estimate**, with no external calibration. Your device starts at 1000 and uses K = 32. After a completed bot match it adds the rounded value of `32 × (score − 1/(1 + 10^((opponent − player)/400)))`, floored at 100. Win, draw and loss scores are 1, 0.5 and 0. A restored finished match cannot award points again. No public ranking or user account is involved.

## Themes

Select the palette icon for 20 board presets, six independent piece finishes, color editing, import and export. The optional JSON keys `pieces` (classic, porcelain, midnight, gold, jade, crystal), `ivory` and `obsidian` customize the hand-drawn vector pieces. Applying a theme saves it locally. To create an external theme, copy [Aurora.json](Resources/Aurora.json), edit the values and import from Files. Each color is six hexadecimal RGB digits without a hash. Files must be at most 4096 bytes. Use a dark backdrop, bright accent and clearly contrasting tiles. Invalid files leave the active theme unchanged.

```json
{"name":"Aurora","light":"DBFCED","dark":"385381","accent":"8EFFCB","backdrop":"101B33","pieces":"crystal","ivory":"F1FAFF","obsidian":"281A5B"}
```

## Verify and build

```sh
swift test -c release
xcodegen generate
xcodebuild -project Chess1048.xcodeproj -scheme Chess1048 -configuration Release \
  -destination 'generic/platform=iOS' -derivedDataPath DerivedData \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO build
```

The suite enumerates all starts and 1,920 isolated Chess960 castling cases, checks classical depth-three perft (8,902), and exercises special moves, variant interactions, AI, local saves and undo. [Server/check.py](Server/check.py) tests two clients against a running local arbiter.

[GitHub Actions](.github/workflows/build-ipa.yml) tests the Swift package and server, generates the project on macos-latest, builds for physical iOS, verifies the payload and uploads **Chess1048-unsigned**. Open Actions → Dachess iOS → successful run → Artifacts. Extract the downloaded ZIP once to get **Chess1048.ipa**. A pushed v-prefixed tag also creates a GitHub release. The separate Dachess-Previews artifact contains Arabic and English home and match screenshots generated by an iPhone simulator using fixture data only in Debug builds.

**Signing is required for installation on standard iOS.** The unsigned IPA is a packaging artifact. Develop on a phone with Xcode automatic signing, or use an appropriate signed distribution archive and provisioning profile. A simulator runs the simulator build from Xcode. Before distribution, test on physical iPhones and iPads, review privacy disclosures for your match host, and verify the two-device connection and accessibility.

## Repository map

- App contains the SwiftUI entry point and observable game view model.
- Models contains pieces, preferences, ratings, bilingual text and the guest protocol.
- Engine contains the catalog, legal move generator, effects and match history.
- AI contains the search. Views contains the lobby, board, themes, history and guide.
- Resources contains the crystal app icon, portrait atlas, example palette and privacy manifest.
- Server contains the Swift arbiter, HTTP adapter, container and integration test.
- Tests contains the Swift package tests.

## Create and push a new GitHub repository

Run from the extracted Dachess directory. Install the GitHub CLI and authenticate if needed. These commands create a private repository. Use --public instead if you want it public. For an existing remote, skip gh repo create and use git remote add origin with its URL.

```sh
gh auth login
git init
git add .
git commit -m "Build Dachess for iOS with Chess1048 and guest matchmaking"
git branch -M main
gh repo create Dachess --private --source=. --remote=origin
git push -u origin main
```

Optional versioned release after checking the first build.

```sh
git tag v1.0.0
git push origin v1.0.0
```
