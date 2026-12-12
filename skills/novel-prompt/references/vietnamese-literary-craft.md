# Vietnamese Literary Craft and Scene-Dependent Address

Distill these mechanics directly into `STYLE`, `CHARACTER VOICE AND PRONOUNS`, and `IDIOMS, SLANG, PROFANITY, ONOMATOPOEIA` in `system_prompt.md` — the translation model at runtime sees only `system_prompt.md`.

## 1. Priority: Tín before Đạt and Nhã

- **Tín (Accuracy):** Preserve source facts, actors, recipients, negations (`không/chưa/chẳng/đừng`), modality/epistemic uncertainty (`perhaps`, `might`, `có lẽ`—never turn hedged prose into definite claims), deliberate ambiguity, chronology, exact numbers/units, POV, emotional force, deliberate repetition, and dialogue/action beat timing. Avoid padding unstated specificity (`the vehicle` ≠ `chiếc xe đạp`) or over-clarifying figurative/indirect lines.
- **Đạt (Naturalness):** Translate sense-by-sense using idiomatic Vietnamese clause structure and direct verbs without adding implied feelings or dropping propositions. Apply the **blind-read test**: hide the source—does it read like native Vietnamese fiction?
- **Nhã (Voice fidelity):** Match the **author's** tone, genre, imagery, restraint, tempo, and humor—avoiding false elegance (*ennoblement*) or smoothing deliberate fragments/quirks (*normalization*). Keep crisp prose crisp, modern banter modern, and classical narration composed without forced flowery padding.

## 2. Core Vietnamese Syntax & Anti-Translationese (for `STYLE`)

1. **Topic–Comment (`Đề–Thuyết`) & Serial Verb Chains (`Chuỗi động từ nối tiếp`):**
   - Front-load time, place, or condition as Topic (`Đề`) before action (`Thuyết`) when natural (*"The chief always complained like that when drunk"* → *"Mỗi khi say khướt, trưởng làng bao giờ cũng càu nhàu như thế"*).
   - Chain consecutive same-subject actions directly without mechanical `"và sau đó"` / `"rồi thì"`, dropping repeated subjects once clear (*"He stood up, walked to the window, and looked out"* → *"Anh đứng dậy, bước đến bên cửa sổ, nhìn ra ngoài"*).
   - Split overloaded English relative/participle chains (`who/which/that`, `-ing`) into crisp Vietnamese clauses without shattering cohesive paragraphs into choppy 1–2 sentence lines.
2. **Semantic Aspect over Mechanical Tense (`đã / đang / sẽ`):**
   - Once past timeframe is clear, drop repetitive `"đã"` on subsequent verbs; keep `"đã"` for completed contrast, distance, or sequence shifts.
   - Avoid translating habitual/stative `was/were + -ing` as `"đang"` or conversational `will` as `"sẽ"` (*"I'll head home"* → *"Tôi về nhé"*). Prefer exact aspect markers (`vừa`, `mới`, `từng`, `sắp`, `hay`, `thường`) and correlatives (`đang... thì`, `vừa... xong`, `chưa... đã`, `mới... đã`).
3. **Directional Verb Complements (`Bổ ngữ chỉ hướng`):**
   - Attach natural directional complements (`ra, vào, lên, xuống, đi, lại, về, sang, qua, tới/đến`) to motion, posture, gaze, and emotion verbs (*"ngã xuống"*, *"rời đi"*, *"ngước lên"*, *"giọng trầm xuống"*, *"cơn giận bùng lên"*).
4. **Active Direct Verbs, Classifiers & Anti-Slop:**
   - Replace nominalizations (`"sự/việc + V"`), weak verb wrappers (`"thực hiện việc"`, `"tiến hành"`, `"đưa ra sự"`), and `-ly` calques (`"một cách + adj"`) with direct verbs, specific adverbs, or fitting từ láy / từ tượng hình / từ tượng thanh.
   - Prefer expressive classifiers (`nỗi, niềm, mối, cơn, luồng, tấm`) over cold `"sự"` (*"nỗi buồn"*, *"cơn giận"*, *"mối lo"*).
   - Convert `"bị/được ... bởi"` passives to active or Topic–Comment clauses unless narrative focus belongs on the affected party (*"The blade was shattered by his palm"* → *"Một chưởng của hắn đánh nát thanh đao"*).
   - Drop redundant possessives (`"của anh ấy/cô ấy/hắn/nó"`) on body parts, clothing, faculties, or held weapons (`"nắm chặt chuôi kiếm"`, `"nhíu mày"`, `"trong lòng"`), redundant `"tất cả"` before `"các"`, extraneous `"rằng/mà"`, and weak filler openers (`"Thật là..."`, `"Có vẻ như..."` when the source states direct observation); use `classifier + noun` anaphora (`"vị trưởng lão"`, `"người hiệp sĩ"`) rather than repeating pronouns every clause.
   - Avoid stacking synonymous two-syllable compounds mechanically (`"xấu xí gớm ghiếc"`, `"chần chừ ngần ngại"`), accidental word doubles (`"từng chút một một..."`), and repetitive AI templates (`"không phải..., mà là..."`, monotonic time-marker openers). Lock one `i/y` spelling standard per book (default: `kỹ, lý, mỹ, kỳ`).
5. **Register-Matched Numerals, Units & Combat Lexicon:**
   - In modern, urban, sci-fi, or LitRPG settings, use contemporary Vietnamese numerals (`hai mươi nghìn`, `hàng chục nghìn`), standard metric symbols (`cm`, `m`, `km`, `kg` instead of spelled-out `xăng-ti-mét`, `ki-lô-gam`), and modern action phrasing (`một đòn`, `một chiêu`, `một pha`).
   - Reserve archaic scales and martial idioms (`vạn`, `trượng`, `xích`, `một hiệp giao phong`) strictly for historical, Murim, wuxia, or xianxia settings—confining them to archaic worlds/floors in hybrid novels.
6. **Functional Rhythm, Landing-Word Weight & Cultural Fit:**
   - Place the strongest word at sentence end using natural Vietnamese syntax (*landing-word weight*); preserve functional rhythm (short = shock/finality, long = accumulation, fragments = urgency/breathlessness, repetition = grief/obsession) and avoid repeating the same ending word across consecutive sentences.
   - **No cultural anachronisms:** never inject Vietnamese-local idioms (`"vắng như Chùa Bà Đanh"`) into foreign worlds.
   - **Cross-text compensation:** when a pun or sound pattern cannot translate literally, compensate with an equivalent touch in a nearby clause instead of breaking immersion with `(chơi chữ trong nguyên tác)`.

## 3. Dialogue Cadence, Action Beats, Monologue & Scene-Local `Xưng Hô`

- **Spoken dialogue vs. narration vs. internal monologue:**
  - Dialogue must sound spoken by that character: natural clause length, ellipses, interjections, and sentence-final modal particles (`à, ừ, nhỉ, nhé, đấy, thôi, mà, chứ, cơ, hả, sao, đâu, ạ`) matched to hierarchy, closeness, and mood.
  - **Dialogue action beats & speech verbs:** Replace mechanical `"hắn nói" / "cô hỏi" / "anh đáp"` loops with sharp contextual speech verbs (`đáp gọn`, `hỏi khẽ`, `hừ lạnh`, `cười khẩy`, `quát lên`, `lẩm bẩm`) or omit redundant `"nói"` when an adjacent action beat already identifies the speaker.
  - **Spoken interjections, profanity & stage-direction verbs:** Never put action-verb descriptions (`"Tặc lưỡi!"`, `"Hắng."`, `"Thở dài,"`, `"Nuốt!"`, `"Rên rỉ."`) or raw English interjections (`"Heh"`, `"Ugh"`, `"Pfft"`) inside dialogue quotes. Convert spoken vocalizations to natural Vietnamese sounds (`Chậc / Chậc chậc`, `Khụ / E hèm`, `Haizz`, `Hê / Hê hê`, `Pfft/Snort` -> `Phì / Xì / Hứ` not `Phụt`, `Hự / Ư`) or move physical beats (`Ực!`, `Sụt sịt!`) outside quotation marks. Rotate reactive exclamations matched to speaker archetype (`Ủa`, `Hả`, `Gì cơ`, `Thiệt tình`, `Ái chà`, `Không đời nào`) instead of spamming `"Trời ạ / Trời ơi"`. Match profanity to the actual target—avoid human-gendered curses (`thằng khốn nạn`) when cursing a situation, system, or inanimate object (`đồ khốn`, `khốn kiếp`).
  - **Voice profile & first-person narration vs. inner self-talk:** Anchor narrator/character voice in `<NOVEL_PROFILE>` along four concrete axes (formality, emotional exposure, vocabulary density, rhythmic energy). Keep internal monologue distinct from spoken dialogue without forcing polite spoken markers into silent thought, and lock the narrator's pronoun split explicitly (e.g., modern narration `tôi` vs. unguarded inner self-talk `mình`, or `ta` throughout archaic POV) so chapters never drift.
- **Bidirectional scene-local address (`A → B` and `B → A`):**
  - Silently check every dialogue turn independently in both directions: speaker, addressee, witnesses, confirmed age/rank/generation, kinship, public vs. private setting, intimacy/contempt, disguise, speaker knowledge, and timeline stage.
  - Keep register stable within a scene unless the source motivates a shift. Use any supplied Glossarion chapter-gated `relations` column as supporting evidence without letting later-chapter knowledge leak into earlier scenes.
  - Match pronoun family to the setting: Murim/wuxia/xianxia (`ta/ngươi`, `tại hạ/các hạ`, `tiền bối/vãn bối`, `sư phụ/đệ tử`, `huynh/tỷ/đệ/muội`) versus feudal/Western/modern (`cha/mẹ–con`, `tôi–ngài/cậu/anh/chị/em`, `mày–tao`). Never apply a global ban on neutral/family pronouns (`cha/mẹ/con`, `tôi`, `mình`) where source context calls for them; reserve `hắn/gã/ả/mụ/lão/y` for fitting viewpoint/distance rather than assigning mechanically by gender.
