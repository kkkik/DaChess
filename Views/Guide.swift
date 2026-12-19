import SwiftUI

struct Guide: View {
    let l: Language
    var body: some View {
        List {
            Section("Chess1048") {
                Text(l("0–959 are Chess960. #518 is classical. 960–1047 add mirrored pawn lines and minor-piece outposts. Daily changes at 00:00 UTC.",
                       "٠–٩٥٩ شطرنج فيشر. ٥١٨ البداية الكلاسيكية. ٩٦٠–١٠٤٧ تضيف بيادق متقدمة ومواقع متناظرة للفيلة والأحصنة. تتغير اليومية عند منتصف الليل UTC."))
                Text(l("Castle by moving your king onto its rook. The king finishes on c or g and the rook on d or f. Draws are automatic on threefold repetition or 50 moves each without progress.",
                       "للتبييت حرّك الملك إلى رخه. ينتهي الملك على c أو g والرخ على d أو f. التعادل تلقائي بعد تكرار ثلاثي أو ٥٠ نقلة لكل طرف دون تقدم."))
            }
            Section(l("Fusion tree", "شجرة الدمج")) {
                Text(l("Move onto a glowing ally. One turn, one new piece. Pawns can merge one step ahead or diagonally.",
                       "تحرّك إلى حليف متوهج لدمجه في دور واحد. يدمج البيدق أمامه خطوة أو قطريًا."))
                ForEach(Kind.recipes.indices, id: \.self) { index in
                    let (a,b,k) = Kind.recipes[index]
                    VStack(alignment: .leading, spacing: 5) {
                        Label(l.piece(a) + " + " + l.piece(b) + " = " + l.piece(k), systemImage: k.emblem)
                            .font(.subheadline.bold())
                        Text(k.rawValue + " · " + l.motion(k)).font(.caption).foregroundStyle(.secondary)
                    }
                }
            }
            Section(l("Extra rules", "قواعد إضافية")) {
                Text(l("Entropy · Leaving or landing adds a crack. Orange means two. A third use creates a permanent void, taking any arriving piece. Kings cannot fall. Only leaps cross voids.",
                       "الانهيار • كل مغادرة أو هبوط يضيف شرخًا. البرتقالي شرخان. الاستخدام الثالث يفتح فراغًا دائمًا يبتلع من يهبط عليه عدا الملك الممنوع من ذلك. القفز فقط يعبره."))
                Text(l("Loyalty · Starts at 100. Exposed under attack −15, nearby lost pawn not recaptured −10, idle during repeated queen moves −12. Defense +5, team captures up to +10. At zero, the piece refuses one own turn then returns at 30.",
                       "الولاء • يبدأ عند ١٠٠. التهديد دون حماية −١٥، خسارة بيدق قريب بلا رد −١٠، إهمال القطع بتكرار الوزير −١٢. الحماية +٥ والأخذ الجماعي حتى +١٠. عند الصفر تتمرد القطعة دورًا وتعود عند ٣٠."))
                Text(l("Fog · See your pieces, controlled squares, legal destinations and king neighbors. The log opens at game end.",
                       "الضباب • ترى قطعك والمربعات المسيطر عليها والوجهات القانونية وحول الملك. يفتح السجل عند النهاية."))
                Text(l("Ghost · Before every fourth own move, copy a non-king onto a safe empty destination. An enemy capture attempt reveals it for free. Occupation or verification by attack after a move dissolves it.",
                       "الوهم • قبل كل نقلة رابعة لك انسخ قطعة غير الملك إلى هدف فارغ آمن. محاولة أخذها تكشفها مجانًا. تختفي عند احتلال مربعها أو كشفها بخط هجوم بعد النقلة."))
                Text(l("Cooldown · A timer marks pieces that must rest for one own turn unless no other reply to check exists.",
                       "الإرهاق • المؤقت يعني راحة لدور واحد إلا عندما لا يوجد أي رد آخر على الكش."))
            }
            Section("Elo") {
                Text(l("Local practice estimate starting at 1000. Only completed bot games count. Bot names are fictional presets of Dachess AI. No official ratings.",
                       "تقدير محلي يبدأ من ١٠٠٠ ويحتسب مباريات البوت المكتملة فقط. أسماء البوتات إعدادات لمحرك اللعبة وليست تقييمات رسمية."))
            }
        }.navigationTitle(l("Rules & fusion", "القواعد والدمج"))
    }
}

@MainActor
struct History: View {
    @Bindable var game: GameModel
    var l: Language { game.lang }
    var body: some View {
        List {
            if let match = game.match, !match.position.rules.fog || game.result != .playing {
                ForEach(match.records.indices, id: \.self) { index in
                    let record = match.records[index]
                    VStack(alignment: .leading, spacing: 4) {
                        HStack {
                            Text(String(index / 2 + 1) + " · " + l.side(record.side))
                            Spacer()
                            Text(record.notation).monospaced().environment(\.layoutDirection, .leftToRight)
                        }
                        if let k = record.captured { Text(l("Captured ", "أخذ ") + l.piece(k)) }
                        if let k = record.consumed { Text(l("Fused with ", "دُمج مع ") + l.piece(k)) }
                        if let k = record.collapsed { Text(l("Lost to void · ", "سقط في الفراغ • ") + l.piece(k)) }
                    }
                }
            }
        }.navigationTitle(l("Move history", "سجل النقلات"))
    }
}
