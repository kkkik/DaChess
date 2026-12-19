import SwiftUI

@MainActor
struct Preferences: View {
    @Bindable var game: GameModel
    @State private var key = ""
    @State private var stored = false
    @State private var error = false
    var l: Language { game.lang }

    var body: some View {
        Form {
            Section {
                Toggle(isOn: $game.sound) {
                    Label(l("Game sounds", "أصوات اللعب"), systemImage: "speaker.wave.2.fill")
                }
                if game.sound {
                    HStack {
                        Button(l("Move", "نقلة")) { Sounds.shared.play(.move) }
                        Spacer()
                        Button(l("Check", "كش")) { Sounds.shared.play(.check) }
                        Spacer()
                        Button(l("Mate", "كش مات")) { Sounds.shared.play(.mate) }
                    }.buttonStyle(.bordered)
                }
            }
            Section("Groq AI") {
                Label(stored ? l("Key saved on this device", "المفتاح محفوظ على هذا الجهاز") :
                        l("Local analysis available", "التحليل المحلي متاح"),
                      systemImage: stored ? "checkmark.shield" : "cpu")
                SecureField(l("Groq API key", "مفتاح Groq API"), text: $key)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
                    .environment(\.layoutDirection, .leftToRight)
                Button(stored ? l("Replace key", "تغيير المفتاح") : l("Save to Keychain", "حفظ في سلسلة المفاتيح")) {
                    save(key.trimmingCharacters(in: .whitespacesAndNewlines))
                }.disabled(key.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                if stored {
                    Button(l("Delete key", "حذف المفتاح"), role: .destructive) { save("") }
                }
                if error { Text(l("Keychain write failed.", "تعذّر الحفظ الآمن.")).foregroundStyle(.orange) }
                Text(l("Request Groq explanations after the game. Only board data, rules, moves, evaluations and result are sent. Your API plan may charge for requests.",
                       "اطلب شرح Groq بعد المباراة. نرسل بيانات الرقعة والقواعد والنقلات والتقييم والنتيجة فقط. قد تُحتسب رسوم على حسابك."))
                    .font(.footnote).foregroundStyle(.secondary)
            }
        }
        .onAppear { stored = CoachKey.read() != nil }
        .navigationTitle(l("Settings", "الإعدادات")).navigationBarTitleDisplayMode(.inline)
    }

    private func save(_ value: String) {
        error = !CoachKey.store(value)
        if !error { stored = !value.isEmpty; key = "" }
    }
}

private extension Grade {
    var color: Color {
        switch self {
        case .brilliant: return Color(hex: "52E3D6")
        case .strong: return Color(hex: "B9ED76")
        case .good: return Color(hex: "95B8FF")
        case .bad: return Color(hex: "FF9788")
        }
    }
}

@MainActor
struct ReviewScreen: View {
    @Bindable var game: GameModel
    let match: Match
    @State private var rows: [TurnReview] = []
    @State private var index = 0
    @State private var processed = 0
    @State private var alternate = false
    @State private var cloud = false
    @State private var sendConfirmation = false
    @State private var coach: Coaching?
    @State private var warning: String?
    @State private var preferences = false
    @State private var scrollToMove = false
    var l: Language { game.lang }

    var body: some View {
        ScrollViewReader { proxy in
          ScrollView {
            VStack(spacing: 16) {
                if rows.isEmpty && warning == nil {
                    progressView
                } else if rows.indices.contains(index) {
                    overview
                    selected(rows[index]).id("comparison")
                    cloudPanel
                    moves
                }
                if let warning, rows.isEmpty {
                    Text(warning).font(.subheadline).foregroundStyle(.orange)
                }
            }.padding(16).frame(maxWidth: 610).frame(maxWidth: .infinity)
          }
          .onChange(of: scrollToMove) { _, _ in
              withAnimation(.easeOut(duration: 0.28)) { proxy.scrollTo("comparison", anchor: .top) }
          }
        }
        .navigationTitle(l("Game review", "تحليل المباراة")).navigationBarTitleDisplayMode(.inline)
        .task {
            guard rows.isEmpty else { return }
            do {
                let items = try await Reviewer.analyze(match) { count in
                    await MainActor.run { processed = count }
                }
                if let turningPoint = items.indices.max(by: { items[$0].comparison.loss < items[$1].comparison.loss }) {
                    index = turningPoint
                }
                rows = items
            } catch is CancellationError {
            } catch { warning = l("Could not reconstruct this save.", "تعذّرت إعادة بناء نقلات هذه المباراة.") }
        }
        .confirmationDialog(l("Send the game to Groq?", "إرسال المباراة إلى Groq؟"),
                            isPresented: $sendConfirmation, titleVisibility: .visible) {
            Button(l("Analyze with Groq", "تحليل عبر Groq")) { cloud = true }
        } message: {
            Text(l("Sends positions, rules, moves, engine scores and result. Your API plan applies.",
                   "تُرسل الوضعيات والقواعد والنقلات وتقييم المحرك والنتيجة. تسري رسوم خطة API الخاصة بك."))
        }
        .task(id: cloud) {
            guard cloud, let key = CoachKey.read() else { return }
            processed = 0
            warning = nil
            do {
                let report = try await Groq.analyze(rows, result: game.result, l: l, key: key) { count in
                    await MainActor.run { processed = count }
                }
                for note in report.notes { rows[note.ply - 1].grade = note.grade }
                coach = report
                scrollToMove.toggle()
            } catch Groq.Failure.credentials {
                warning = l("Check the Groq key in Settings.", "تحقق من مفتاح Groq في الإعدادات.")
            } catch Groq.Failure.limit {
                warning = l("Groq rate limit reached. Try again later.", "وصلت لحد استخدام Groq. أعد المحاولة لاحقًا.")
            } catch Groq.Failure.invalid {
                warning = l("Groq returned an inconsistent review. Local scores retained.",
                            "لم تتوافق إجابة Groq مع نتائج المحرك. بقيت التقييمات المحلية.")
            } catch is CancellationError {
            } catch {
                warning = l("Groq unavailable. Local analysis is ready.", "تعذر الاتصال بـ Groq. التحليل المحلي جاهز.")
            }
            cloud = false
        }
        .sheet(isPresented: $preferences) {
            NavigationStack {
                Preferences(game: game).toolbar {
                    ToolbarItem(placement: .confirmationAction) { Button(l("Done", "تم")) { preferences = false } }
                }
            }
        }
    }

    private var progressView: some View {
        VStack(spacing: 14) {
            ProgressView(value: Double(processed), total: Double(max(1, match.records.count)))
            Text((cloud ? "Groq" : l("Analyzing", "تحليل")) + "  \(processed) / \(match.records.count)")
                .font(.caption.monospacedDigit())
        }.padding()
    }

    private var overview: some View {
        VStack(spacing: 12) {
            HStack {
                Text(l.result(game.result)).font(.headline)
                Spacer()
                Text(coach == nil ? l("Local", "محلي") : "Groq AI").font(.caption.bold()).foregroundStyle(.tint)
            }
            HStack(spacing: 5) {
                ForEach(Grade.allCases, id: \.self) { grade in
                    Button {
                        if let i = rows.firstIndex(where: { $0.grade == grade }) { jump(i) }
                    } label: {
                        VStack(spacing: 5) {
                            Text("\(rows.filter { $0.grade == grade }.count)")
                                .font(.system(.title2, design: .rounded, weight: .bold))
                            Text(grade.label(l)).font(.caption.weight(.medium)).lineLimit(1).minimumScaleFactor(0.7)
                            HStack(spacing: 4) {
                                ForEach(Side.allCases, id: \.self) { color in
                                    Circle().fill(color == .white ? Color.white : Color.black)
                                        .frame(width: 8, height: 8).overlay(Circle().stroke(.gray, lineWidth: 0.5))
                                    Text(String(rows.filter { $0.grade == grade && $0.before.turn == color }.count))
                                        .font(.caption2.monospacedDigit())
                                }
                            }
                        }.frame(maxWidth: .infinity).padding(.vertical, 9)
                            .foregroundStyle(grade.color)
                            .background(grade.color.opacity(0.10), in: RoundedRectangle(cornerRadius: 12))
                    }.buttonStyle(.plain)
                }
            }
            EvaluationChart(rows: rows, index: index, jump: jump)
            HStack {
                Text(l("White advantage ↑", "تفوق الأبيض ↑"))
                Spacer()
                Text(l("Black advantage ↓", "تفوق الأسود ↓"))
            }.font(.caption2).foregroundStyle(.secondary)
        }
    }

    private func jump(_ i: Int) {
        guard rows.indices.contains(i) else { return }
        alternate = false
        index = i
    }

    private func selected(_ row: TurnReview) -> some View {
        VStack(spacing: 10) {
            HStack {
                Button { jump(index - 1) } label: { Image(systemName: "chevron.backward").frame(width: 38, height: 36) }
                    .disabled(index == 0)
                Spacer()
                Text(verbatim: "\(index / 2 + 1)\(index.isMultiple(of: 2) ? "." : "...") \(row.notation)")
                    .font(.headline.monospaced()).environment(\.layoutDirection, .leftToRight)
                Text(row.grade.mark + " " + row.grade.label(l)).foregroundStyle(row.grade.color).bold()
                Spacer()
                Button { jump(index + 1) } label: { Image(systemName: "chevron.forward").frame(width: 38, height: 36) }
                    .disabled(index == rows.count - 1)
            }
            BoardView(game: game, p: row.board(best: alternate), size: 270,
                      reviewMove: alternate ? row.comparison.best : row.played)
                .allowsHitTesting(false).clipShape(RoundedRectangle(cornerRadius: 10))
            Picker(l("Variation", "النقلة"), selection: $alternate) {
                Text(l("Played", "الملعوبة") + " " + row.notation).tag(false)
                Text(l("Best", "الأفضل") + " " + row.suggestion).tag(true)
            }.pickerStyle(.segmented)
            Text(coach?.notes[index].explanation ?? row.localExplanation(l))
                .frame(maxWidth: .infinity, alignment: .leading).font(.subheadline)
            HStack {
                Text(l("Depth", "العمق") + " \(row.comparison.depth)")
                Spacer()
                Text(l("Ply", "النقلة") + " \(index+1) / \(rows.count)")
            }.font(.caption).foregroundStyle(.secondary)
        }
    }

    private var cloudPanel: some View {
        VStack(alignment: .leading, spacing: 10) {
            if let coach {
                Label("Groq AI", systemImage: "sparkles").font(.headline)
                Text(coach.summary).font(.subheadline)
            } else if cloud {
                progressView
            } else {
                Button {
                    if CoachKey.read() == nil { preferences = true } else { sendConfirmation = true }
                } label: {
                    Label(l("Explain with Groq AI", "شرح المباراة عبر Groq AI"), systemImage: "sparkles")
                        .frame(maxWidth: .infinity)
                }.buttonStyle(.bordered)
            }
            if let warning { Text(warning).font(.footnote).foregroundStyle(.orange) }
            Text(l("Estimated move quality from a time-limited search. AI explanations can be wrong.",
                   "التصنيفات تقديرية وتعتمد على بحث محدود الوقت. قد يخطئ الشرح الآلي."))
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private var moves: some View {
        LazyVStack(spacing: 6) {
            HStack {
                Text(l("Moves", "النقلات")).font(.headline)
                Spacer()
                Text(l("Best", "الأفضل")).font(.caption)
            }
            ForEach(rows) { row in
                Button {
                    jump(row.id)
                    scrollToMove.toggle()
                } label: {
                    HStack {
                        Text(String(row.id / 2 + 1)).foregroundStyle(.secondary)
                        Circle().fill(row.before.turn == .white ? Color.white : Color.black)
                            .frame(width: 11, height: 11).overlay(Circle().stroke(.gray))
                        Text(row.notation).monospaced()
                        Text(row.grade.mark).bold().foregroundStyle(row.grade.color)
                        Spacer()
                        Text(row.suggestion).monospaced().foregroundStyle(.secondary)
                    }.font(.subheadline).padding(11)
                        .background(.white.opacity(row.id == index ? 0.16 : 0.045), in: RoundedRectangle(cornerRadius: 12))
                }.buttonStyle(.plain)
            }
        }
    }
}

private struct EvaluationChart: View {
    let rows: [TurnReview]
    let index: Int
    let jump: (Int) -> Void
    var body: some View {
        GeometryReader { proxy in
            Canvas { ctx, size in
                let step = size.width / CGFloat(max(1, rows.count))
                for row in rows {
                    let height = size.height * 0.5 * CGFloat(tanh(Double(row.whiteScore) / 450))
                    let bar = CGRect(x: CGFloat(row.id) * step, y: size.height / 2 - max(0, height),
                                     width: step, height: max(1, abs(height)))
                    ctx.fill(Path(bar), with: .color(height > 0 ? .white : .black))
                }
                let marker = CGRect(x: (CGFloat(index) + 0.5) * step - 1, y: 0, width: 2, height: size.height)
                ctx.fill(Path(marker), with: .color(rows[index].grade.color))
            }
            .background(.white.opacity(0.18)).clipShape(RoundedRectangle(cornerRadius: 9))
            .gesture(DragGesture(minimumDistance: 0).onChanged { value in
                let fraction = value.location.x / max(1, proxy.size.width)
                jump(min(rows.count - 1, max(0, Int(fraction * CGFloat(rows.count)))))
            })
        }.frame(height: 56).environment(\.layoutDirection, .leftToRight)
    }
}
