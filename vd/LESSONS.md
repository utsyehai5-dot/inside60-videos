# ViralDecoded — Lessons (update 48h after every upload)

Channel: ViralDecoded (@ViralDecodedTV) · Zapier YouTube connection id `021843dd-902e-85c7-b3e2-1fa2ee5c2627` (YouTube #3).
Audience: US/UK/CA/AU · English only · upload 5–9 pm US Eastern · max 1 strong video per day.
Quality gate: 10-point score card, every item ≥ 8, max 2 fix rounds, else cancel.

## Production notes (Ep 1, 1 Dec 2026)
- Research: YouTube search URL with `sp=CAMSAggC` (today, by views) / `CAMSAggD` (this week, by views) works; `dhoond.py --naya` fails (ytsearchdate unsupported in current yt-dlp).
- Always check *this week's* version of a story: the July AES news looked like the topic, but the actual viral wave (24–30 Nov) was the RSA "factoring bombshell" rumor.
- Voice: owner rule = `en-US-AndrewNeural` +8% (tested Christopher and BrianMultilingual too).
- Engine: vd/kit/engine.py (cairo motion graphics). Avoid glyphs Anton lacks (✓ ✗ ≠ ₿). Call `cr.new_path()` after text to stop stray lines.

## Production notes (Ep 2, 1 Dec 2026)
- Zapier upload returns publicStatsViewable=true even when "false" is sent: like counts are NOT hidden via API; owner may need to hide them in Studio.
- The YouTube connection's Zapier *default* is a different channel: always pass connection_id explicitly.
- Weekly search (CAMSAggD) beats daily for finding waves: Riemann/AI proof had 2.4M (Fireship), 1.8M (Numberphile), 1.0M (Sky News) long videos but almost no strong Shorts -> gap.
- Caption bug fixed: key-word pop ate the spaces ("amillion-dollarmath"); engine now adds 14px gap between caption words (Ep1 video still has the old spacing).
- Hook frame: draw the hook visual fully at t=0 (no fade/scale from 0) so the Short's first frame works as the cover.

## Production notes (Ep 3, 2 Dec 2026)
- Wave found via `trend.py "AI"` today-by-views (KNN "AI collapses after saying A 100 times" 623K) then `"Emma AI"` weekly: 10+ videos 80K–620K in a week, but explainers were tiny (best 20K) -> "why it happens" gap.
- Pattern: viral AI *reaction* waves (people poking a bot) get huge views; our angle = the mechanism (tokens, next-word guess) + a scary real precedent (2023 DeepMind "poem forever" data leak).
- Engine: added generic code-drawn chatbot face `avatar_face()` (no real person's likeness) + visuals ahook/emma/tokens/guess/poem/leak/cost/loopA. Keep tall layouts in WIDE set.
- Ep1 views at day 1: 33. Too early for lessons; first real read on 3 Dec.

## Production notes (Ep 4, 3 Dec 2026)
- Pivot to money niche: Buffett's death (1 Dec) had Shorts at 300K–1M views within 48 h, far above any AI explainer wave.
- Owner's rule: researcher mode, ship within hours of a wave instead of next day 23:30.
- Hook card claims must be literally true: "kids get ~0%" changed to "NOT FOR HIS KIDS" (0.5% via will is unknown).

## Production notes (Ep 5, 3 Dec 2026, researcher run 08:40 UTC)
- Wave: Jensen Huang/Nvidia China-chips hearings: 10+ videos 100K-670K today (Daily Show, MS NOW, CNN, Fox Business); best Short only ~27K -> explainer gap ("how do banned chips get there").
- Kept it non-partisan: skipped the Trump/ballroom and affair/spy angles; every claim attributed (Reuters, Bloomberg, lawmakers), plus "not charged / denies wrongdoing".
- Day 3 views: Ep1 36, Ep2 47 (flat). Money/business waves are the bet now.

## Production notes (Ep 6, 4 Dec 2026, researcher run 00:30 UTC)
- Wave: NSA + 8 tech companies encryption warning (2 Dec) -> bitcoin -14% to ~$51K (3 Dec). Long videos 100K-260K (Fox, Timcast, CNBC, Benjamin Cowen), but no Short above ~15K -> Shorts gap.
- Money angle over tech angle (Ep1 covered AI vs encryption and got 39 views): "a warning with zero details wiped $190B" + who won (Cloudflare +10%, Zcash +20%).
- Day 4 views: Ep1 39, Ep2 80, Ep3 2, Ep4 25, Ep5 21. Still no traction; money waves remain the bet.
- Zapier returned publicStatsViewable=true despite "false" param — check later if likes are hidden.

## Production notes (Ep 7, 4 Dec 2026, researcher run 04:30 UTC)
- No money wave this run (checked news/billionaire/money/stock market/crypto/AI/Elon). Biggest fresh halal wave: LA earthquakes (new M4.0 on 3 Dec; 100K-1M+ videos today, Shorts only raw news clips).
- Angle: how your phone warns you first (P vs S waves, ShakeAlert) + money hook (proposed $25.2M cut, stopgap ends Dec 11). Science niche test.
- Hook frame fix: first frame must already show the payoff visual (phone alert + headline), not an empty phone.
- Day 4.2 views: Ep1 40, Ep2 93, Ep3 16, Ep4 25, Ep5 23, Ep6 16.

## Views check (4 Dec 20:30 UTC, researcher run; daily cap already hit, nothing made)
- Ep6 Bitcoin 247 (best so far, money+crash angle), Ep2 95, Ep1 40, Ep3 38, Ep4 25, Ep5 23, Ep7 21.

## Production notes (Ep 8, 5 Dec 2026, researcher run 00:30 UTC)
- Wave: OpenAI revenue miss (WSJ, ~$50B run rate flat, ~20% under Q4 target) + $45B 2026 cash burn (The Information) -> AI stock selloff 4 Dec. Videos 200K-800K (AI bubble / OpenAI money pit), no Short above ~150 views -> Shorts gap.
- Angle: one number you can feel: $45B/yr = ~$1,427 every second (hook card + ticking clock), loop "count it again".
- Engine: attach_punct now keeps multi-word TTS tokens ("Wall Street", "1,400 dollars") in captions.
- Views 5 Dec 00:30 UTC: Ep6 Bitcoin 249, Ep2 95, Ep3 45, Ep1 40, Ep7 28, Ep4 26, Ep5 23. Subs 2. Money+crash angle still the only one with pull.

## Production notes (Ep 9, 5 Dec 2026, researcher run 04:30 UTC)
- Nvidia "bailout/nationalized" (1.2M) was > 48 h old (28 Nov) -> skipped. Wave: Nov jobs report (4 Dec): -6K payrolls vs ~90K forecast; videos 130K-265K, top Short ~11K raw clip.
- Angle: the paradox "lost jobs but unemployment fell" (labor force -178K; unemployed -200K, employed +22K, BLS Table A-1) -- explainer nobody did as a Short.
- Fix: beats that open with a lead-in phrase need placeholder boxes ("?") from 0.1 s, never an empty screen.
- Views 5 Dec 04:30 UTC: Ep6 Bitcoin 250, Ep2 95, Ep3 50, Ep1 40, Ep7 38, Ep4 26, Ep5 23, Ep8 8.

## Views check (5 Dec 12:30 UTC, researcher run; daily cap already hit (Ep8+Ep9), nothing made)
- Ep6 Bitcoin 250, Ep2 95, Ep3 58, Ep7 41, Ep1 40, Ep4 26, Ep8 26, Ep5 23, Ep9 5.

## Views check (5 Dec 16:30 UTC, researcher run; daily cap already hit (Ep8+Ep9), nothing made)
- Ep6 Bitcoin 250, Ep2 95, Ep3 58, Ep7 41, Ep1 40, Ep8 28, Ep4 26, Ep5 23, Ep9 10.

## Production notes (Ep 10, 6 Dec 2026, researcher run 00:35 UTC)
- Wave: P = BQP rumor (viral X post 4 Dec, "OpenAI proved laptops = quantum", denied within hours) -> bitcoin below $42K, $4.3B liquidations, IonQ/Rigetti/D-Wave -10%+. Long videos 100K-190K (Blocktrainer, Abhishek Kar, Neeraj Joshi); P=BQP Shorts under ~40K -> explainer gap.
- Sequel to Ep6 (our best, 250 views): same money+crash lane, new angle = the twist that quantum stocks fell too.
- Left the poster unnamed ("one post"), quoted the denial only as published.
- Views 6 Dec 00:35 UTC: Ep6 Bitcoin 250, Ep2 95, Ep3 58, Ep7 44, Ep1 40, Ep8 28, Ep4 26, Ep5 23, Ep9 10.

## Production notes (Ep 11, 6 Dec 2026, researcher run 04:30 UTC)
- Wave: Nvidia late 10-Q (NT 10-Q Fri 4 Dec) -> stock -7.8%, ~$270B. 100K+: Mario Lochner 189K, MBC 248K; 10-Q explainer Shorts all < 20K -> gap. Angle: "missed homework deadline" + countdown to Wed 9 Dec.
- Dec 4 2026 is a Friday (Dec 5/6 = weekend): check weekday before writing "Friday".
- Zapier upload response showed publicStatsViewable true even with "false" sent; check in Studio if it matters to the owner.
- Views 6 Dec 04:30 UTC: Ep6 Bitcoin 250, Ep2 95, Ep3 58, Ep7 45, Ep1 40, Ep10 31, Ep8 28, Ep4 26, Ep5 23, Ep9 10.

## Results log
| Date | Video | Views 48h | Avg view duration | CTR | Lesson |
|---|---|---|---|---|---|
| (pending) | Ep1 Short: AI vs your bank's lock (gHTJuTXpW4E, live 1 Dec 23:30 UTC) | | | | |
| (pending) | Ep1 Long: cancelled at quality gate | | | | |
| (pending) | Ep2 Short: AI "Solved" a $1M Math Problem (mvI7N-tUVmE, live 2 Dec 23:30 UTC) | | | | |
| (pending) | Ep3 Short: Why AI Breaks When You Say "A" 100 Times (XBOOWkrXSuc, live 3 Dec 23:30 UTC) | | | | |
| (pending) | Ep5 Short: How Banned Nvidia Chips Keep Showing Up in China (oD2ufLu-tGo, live 3 Dec 10:00 UTC) | | | | |
| (pending) | Ep6 Short: Bitcoin Crashed Over a Warning With ZERO Details (Rmx6URruXOQ, live 4 Dec 02:00 UTC) | | | | |
| (pending) | Ep7 Short: Your Phone Can Feel an Earthquake Before You Do (3I5T29H4Vxw, live 4 Dec 06:00 UTC) | | | | |
| (pending) | Ep4 Short: Buffett Died With $157 Billion (06C-kjUg238, live 3 Dec 14:00 UTC) | | | | |
| (pending) | Ep8 Short: OpenAI Is Burning $1,400 Every Second (a6gTDHo_h20, live 5 Dec 02:00 UTC) | | | | |
| (pending) | Ep9 Short: America Lost Jobs. So Why Did Unemployment Drop? (ELKaC813Uac, live 5 Dec 06:00 UTC) | | | | |
| (pending) | Ep10 Short: A Rumor Said Quantum Is Useless. Bitcoin Crashed (siQPQmPRX5A, live 6 Dec 02:00 UTC) | | | | |
| (pending) | Ep11 Short: Nvidia Missed a Deadline. It Cost $270 Billion (uALYDs52pQE, live 6 Dec 06:00 UTC) | | | | |
| (pending) | Ep12 Short: The Stock Market Never Closes Now (izMcziYoHSQ, live 7 Dec 02:00 UTC) | | | | |
| (pending) | Ep13 Short: Saylor Is $20B Underwater (NHj6SxErNbw, live 7 Dec 06:00 UTC) | | | | |

## Views check (5 Dec 20:30 UTC, researcher run; daily cap already hit (Ep8+Ep9), nothing made)
- Ep6 Bitcoin 250, Ep2 95, Ep3 58, Ep7 43, Ep1 40, Ep8 28, Ep4 26, Ep5 23, Ep9 10. All flat; nothing near 10K.

## Views check (6 Dec 08:30 UTC, researcher run; daily cap already hit (Ep10+Ep11), nothing made)
- Ep6 Bitcoin 250, Ep2 95, Ep3 58, Ep11 Nvidia 57 (2.5 h live, fastest start since Ep6), Ep7 46, Ep1 40, Ep10 34, Ep8 28, Ep4 26, Ep5 23, Ep9 10. Nothing near 10K.

## Views check (6 Dec 12:30 UTC, researcher run; daily cap already hit (Ep10+Ep11), nothing made)
- Ep6 Bitcoin 250, Ep2 95, Ep11 Nvidia 71, Ep3 58, Ep7 47, Ep1 40, Ep10 37, Ep8 32, Ep4 26, Ep5 23, Ep9 10. Nothing near 10K.

## Views check (6 Dec 20:30 UTC, researcher run; daily cap already hit (Ep10+Ep11), nothing made)
- Ep6 Bitcoin 250, Ep2 96, Ep11 Nvidia 85, Ep3 57, Ep7 47, Ep10 42, Ep1 40, Ep8 34, Ep4 26, Ep5 23, Ep9 10. Nothing near 10K.

## Production notes (Ep 12, 7 Dec 2026, researcher run 00:30 UTC)
- Wave: US stocks go 23/5 (Nasdaq + NYSE Arca overnight session opens Sun 6 Dec 9 pm ET). Weekly: Mukul 599K, ANN 235K, Seoul Econ TV 224K/191K, Bloomberg 177K; MBC 330K today. Almost all Asian/long-form; no English Short -> gap.
- Angle = "who's on the other side at 3 a.m.": Asia daytime + Korea's $200B, thin liquidity, limit-only + ±20% bands, Blue Ocean Aug 2024 cancellations. Published exactly at session open (9 pm ET).
- Views 7 Dec 00:30 UTC: Ep6 250, Ep2 96, Ep11 85, Ep3 56, Ep7 47, Ep10 42, Ep1 40, Ep8 34, Ep4 26, Ep5 23, Ep9 5. Nothing near 10K.
- Ep12 Zapier response again showed publicStatsViewable true despite "false".

## Production notes (Ep 13, 7 Dec 2026, researcher run 04:30 UTC)
- Wave: BTC < $50K (Fri 4 Dec) -> Saylor/Strategy >$20B underwater; Saylor "One dot at a time" Sun 6 Dec (Monday 8-K buy expected). 100K+: RiskReversal 310K, Crypto Tips 229K, Dime Logic 137K; all long-form -> Short gap. Money/billionaire angle: underwater AND buying more; bills $1.4B/yr vs $3.7B cash.
- wt('more') matched "more than 20 billion" (first occurrence) -> stamp fired early. Use a unique cue word for timings.
- Avoid dead first second in a beat: start visuals at lt~0.25 instead of waiting for the keyword.
- Views 7 Dec 04:30 UTC: Ep6 250, Ep2 96, Ep12 92 (2.5 h live, best start yet), Ep11 85, Ep3 58, Ep7 47, Ep10 42, Ep1 40, Ep8 34, Ep4 26, Ep5 23, Ep9 5. Nothing near 10K.
- Ep13 Zapier response again showed publicStatsViewable true despite "false".

## Views check (7 Dec 08:30 UTC, researcher run; daily cap already hit (Ep12+Ep13), nothing made)
- Ep13 Saylor 403 (2.5 h live, best start ever — billionaire-underwater money angle works), Ep6 250, Ep12 134, Ep2 96, Ep11 85, Ep3 58, Ep7 47, Ep10 44, Ep1 40, Ep8 35, Ep4 26, Ep5 23, Ep9 5. Nothing near 10K.
- Views 7 Dec 12:30 UTC: Ep13 Saylor 994 (6.5 h live, best ever — billionaire money angle again), Ep6 250, Ep12 134, Ep2 96, Ep11 85, Ep3 58, Ep7 47, Ep10 44, Ep1 40, Ep8 35, Ep4 26, Ep5 23, Ep9 5. Daily cap hit (2 uploads 7 Dec), nothing made.
- Views 7 Dec 16:30 UTC: Ep13 Saylor 1000 (10.5 h, slowing), Ep6 250, Ep12 135, Ep11 97, Ep2 96, Ep10 59, Ep3 58, Ep7 47, Ep1 40, Ep8 35, Ep4 26, Ep5 23, Ep9 5. Daily cap hit (2 uploads 7 Dec), nothing made.
- Views 7 Dec 20:30 UTC: Ep13 Saylor 1100 (14.5 h, still the best), Ep6 250, Ep12 140, Ep11 100, Ep2 96, Ep10 63, Ep3 58, Ep7 47, Ep1 40, Ep8 35, Ep4 26, Ep5 23, Ep9 5. Subs 4. Daily cap hit (2 uploads 7 Dec), nothing made.

## Production notes (Ep 14, 8 Dec 2026, researcher run 00:30 UTC) + Day-7 check
- Day-7 check: no Short has 5K (best Ep13 Saylor 1,100). Switched lead niche from pure "money stories" (crashes/companies) to "billionaire + tech future promise, done as money math" (Musk/AI/robots: bigger US audience, 1M+ interview waves). Money math stays the angle.
- Wave: Musk on Tim Pool ("The Singularity is Here", released Sun 6 Dec): 1.3M + Tablet Mag 1.9M (Musk on God/AI), Timcast 157K, raw clip Short "20 Optimus robots to build houses" 152K; no explainer Short -> gap.
- Angle: his "20 robots = 20x income" claim vs his own Nov quote "I think probably rent them" + ~$30K->$20K build cost (x20 = $400-600K) + buyers late 2027. Kept fair: framed as a question, all quotes attributed.
- Engine: added generic robot() (no brand), robot_grid, pricetag, Ep14 visuals r*. Hook stamp shown from frame 0 (cover).
- Views 8 Dec 00:30 UTC: Ep13 Saylor 1100, Ep6 250, Ep12 140, Ep11 100, Ep2 96, Ep10 63, Ep3 58, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep5 23, Ep9 5. Subs 4.

## Production notes (Ep 15, 8 Dec 2026, researcher run 04:30 UTC)
- Wave: Vincent Bolloré slapped entering Paris court (Mon 7 Dec) as Togo/Guinea ports corruption trial opens (to 17 Dec). 100K+: FRANCE 24 424K, Brut 340K, Channel 4 167K, CNN 133K — all raw slap clips, nobody explains the money -> gap.
- Angle: the slap isn't the story, €375,000 is: 2021 guilty-plea deal ≈ alleged PR value, judge rejected it; €12M company settlement vs €5.7B Africa sale; up to 10 years; he denies. All claims attributed ("prosecutors say").
- edge-tts merges "370,000 euros" / "5.7 billion euros" into ONE word token -> wt('370,000') returns None. Cue on the word before the number.
- TTS "Canal Plus" alone was heard as "can help us" -> give context ("the TV giant Canal Plus").
- Uploads 8 Dec: Ep14 (02:00) + Ep15 (06:00) = daily cap. Month total 15 uploads (30 Zapier tasks).
- Views 8 Dec 04:30 UTC: Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 100, Ep2 97, Ep10 65, Ep3 59, Ep14 Musk 48 (2.5 h), Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep5 23, Ep9 5. Nothing near 10K.
- Ep15 Zapier response again showed publicStatsViewable true despite "false".

## Views check (8 Dec 08:30 UTC, researcher run; daily cap already hit (Ep14+Ep15), nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 100, Ep2 97, Ep10 65, Ep3 61, Ep14 Musk 48 (6.5 h, weak start vs Ep13), Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep5 23, Ep15 Bolloré 16 (2.5 h), Ep9 5. Nothing near 10K.

## Views check (8 Dec 12:30 UTC, researcher run; daily cap already hit, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 100, Ep2 99, Ep14 Musk 89 (10.5 h), Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep5 23, Ep15 Bolloré 16 (6.5 h), Ep9 5. Nothing near 10K.

## Views check (8 Dec 16:30 UTC, researcher run; daily cap already hit, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 100, Ep2 99, Ep14 Musk 93 (14.5 h), Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep15 Bolloré 25 (10.5 h), Ep5 23, Ep9 5. Nothing near 10K.
- yt-dlp flat listing sometimes returns view_count None (first call) — just retry; per-video `yt-dlp -j` hits the bot check from cloud.

## Views check (8 Dec 20:30 UTC, researcher run; daily cap already hit, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 100, Ep2 99, Ep14 Musk 93 (18.5 h, stalled), Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep15 Bolloré 25 (14.5 h, stalled), Ep5 23, Ep9 5. Nothing near 10K.

## Production notes (Ep 16, 9 Dec 2026, researcher run 00:30 UTC)
- Wave: Tesla & SpaceX end merger talks (SEC filings Mon 7 Dec, valuation). 100K+: Brighter with Herbert 201K/126K/111K, DW 116K, Meet Kevin 111K, Korean Short 115K, CNBC 100K. All long-form or non-English -> English money-math Short gap.
- Angle: "Musk vs Musk" — SpaceX sells ~half of Tesla (Q3 $14.6B vs ~$28B) yet worth more; Ives >$475 vs ~$411; Tesla -10.4% (~$170B); Musk 19.8% Tesla (~$30B paper) vs ~82% SpaceX votes. Fair: "independent committees", "he wasn't at the table".
- wt("SpaceX's") matched the FIRST "SpaceX's" in the beat -> early reveal. Same lesson as wt('more'): use a unique cue word.
- First cut was 59.8 s -> trimmed words to 54.9 s. Aim ~110 words for 8 beats.
- Engine: added car(), rocket(), suit() (generic silhouette), scale_() for Ep16 ms* visuals.
- Uploaded 00:40 UTC, publish 02:00 UTC. Month total 16 uploads (32 Zapier tasks).
- Views 9 Dec 00:40 UTC: Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 100, Ep2 100, Ep14 Musk 94, Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep15 Bolloré 25, Ep5 23, Ep9 5. Nothing near 10K.

## Views check (9 Dec 04:30 UTC, researcher run; no clean wave, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep11 101, Ep2 100, Ep14 Musk 94, Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep15 Bolloré 25, Ep16 Musk vs Musk 16 (2.5 h), Ep5 23, Ep9 5. Subs 4. Nothing near 10K.
- Skipped: Iran nationwide fuel shutdown (Fox 544K, Jagran 129K) = active US-Iran war story, contested facts, off-niche/ad-unfriendly. Nvidia (CNN hair-dryer smuggling 445K = March 2026 Supermicro case resurfaced; general-counsel transcript 314K) = same China-chips story as Ep5 + partisan. Nano Banana 3 (DeepMind 135K, Lipsky 98K) = product launch, no money angle. Dem AGs vs AI lawsuits = only one 100K+ video.
- Watch next run: Nvidia 10-Q deadline is today (Wed 9 Dec) — if it files/misses and a 100K+ wave forms, a sequel to Ep11 counts as a NEW event.

## Views check (9 Dec 08:30 UTC, researcher run; no clean wave, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep14 Musk 102, Ep11 101, Ep2 100, Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep16 Musk vs Musk 38 (6.5 h), Ep8 35, Ep4 27, Ep15 Bolloré 26, Ep5 23, Ep9 5. Nothing near 10K.
- Skipped: Nvidia 10-Q delay (Neal Shah 1.2M, Gamers Nexus 881K, CNN 347K, Prof G 337K) = same event as Ep11; new only if Nvidia files/misses the extended deadline today. Microsoft "AI agents talk in a language we don't understand" (CNN 469K, next best 41K) = only one 100K+ video. "Fed hike tomorrow" (Gareth Soloway 186K, Valuetainment 121K) = decision not out yet + interest-rate topic (borderline halal) — revisit only if FOMC decision (Thu 10 Dec) makes a clear money wave with a non-loan angle. Bitcoin crash (TLDR 372K) = covered 3x already.

## Views check (9 Dec 12:30 UTC, researcher run; no clean wave, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep14 Musk 107, Ep11 101, Ep2 100, Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep16 Musk vs Musk 38 (10.5 h), Ep8 35, Ep4 27, Ep15 Bolloré 26, Ep5 23, Ep9 5. Subs 4. Nothing near 10K.
- Skipped: US hemp/THC ban takes effect Fri (ABC 1.3M, Real Awais 240K, Daily America 143K, NewsNation 133K) = real wave but intoxicant topic (not halal for the owner, ad-limited). Jensen Huang Senate testimony (ABC 423K) = 3 Dec, too old + affair/spy angle. Microsoft "AI secret language" (CNN 1.0M) = still only one 100K+ video. Nvidia 10-Q still pending (Prof G 366K) = same event as Ep11 until it files/misses.

## Production notes (Ep 17, 9 Dec 2026, researcher run 16:30 UTC)
- Wave: Microsoft "AI agents talk in neuralese" (Brad Smith blog, Tue 8 Dec). 100K+: CNN 1.9M + 317K, Thai news 283K, ANN 185K, JTBC 132K. English Shorts tiny (55K, 26K) -> explainer gap.
- Angle: what neuralese IS (words are really lists of numbers; neuralese skips the words) + why readable messages caught the July OpenAI-agent hack of Hugging Face (~1,200 agents, ~700 joined, 70,000+ messages, METR). Ban + law by 2027 from Forbes.
- Lesson: a single huge video (CNN 1.0M at 12:30) turned into a real wave 4 h later as other outlets piled in — re-check "only one 100K+" skips on the next run.
- Engine: added numstream(), bubble(), gib(), eye() and nl* visuals. Scale-in from 1.4 on a visible element overflowed the frame before its cue — only scale after the cue.
- 117 words -> 45.8 s. Uploaded 16:40 UTC, publish 18:00 UTC. Month total 17 uploads (34 Zapier tasks).
- Views 9 Dec 16:30 UTC: Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep14 Musk 108, Ep11 101, Ep2 100, Ep16 Musk vs Musk 89 (14.5 h), Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep4 27, Ep15 Bolloré 26, Ep5 23, Ep9 6. Nothing near 10K.

## Views check (9 Dec 20:30 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Ep13 Saylor 1200, Ep6 250, Ep12 140, Ep14 Musk 112, Ep16 Musk vs Musk 107 (18.5 h), Ep11 101, Ep2 100, Ep10 65, Ep3 61, Ep7 47, Ep1 40, Ep8 35, Ep15 Bolloré 28, Ep4 27, Ep17 Neuralese 26 (2.5 h), Ep5 23, Ep9 6. Subs 4. Nothing near 10K.
- Note: local clone was on a detached HEAD, so `git pull` failed — run `git checkout main` before pulling.

## Production notes (Ep 18, 10 Dec 2026, researcher run 00:30 UTC)
- Wave: Nvidia 8-K + delayed 10-Q (Wed 9 Dec, 4:41 pm ET): Huang salary cut to $1, $189M unvested forfeited, 4 execs $15M retention each. Dec 9 videos on Nvidia/Huang: 457K, 351K, 254K, 241K, 231K, 205K, 103K. Top Shorts were memes -> money-math gap.
- Angle: $1 salary vs ~800M family shares (811.5M, Form 4 Sept) -> every $1 stock move = ~$800M; Wed +$2.96 = ~$2.4B. Skipped affair/Trump/indictment angles (not halal-clean, partisan).
- TOOLING: yt-dlp YouTube search (trend.py) and per-video player pages returned 403 / "no player response" this run. Workaround that WORKS and is FREE: Zapier youtube_make_api_get_request (search?order=viewCount&publishedAfter=..., videos?part=statistics&id=...) -> billingTasksUsed 0. Use it for wave tests and our views check when yt-dlp fails.
- Engine: added hv* visuals + pulse(). Grid/visual that waits for a late cue word leaves an empty frame at beat start — start something moving at lt≈0.3.
- 9 beats, ~118 words -> 52.0 s. Uploaded 00:45 UTC, publish 02:00 UTC. Month total 18 uploads (36 Zapier tasks).
- Views 10 Dec 00:35 UTC (YouTube API): Ep13 Saylor 1217, Ep6 250, Ep12 140, Ep16 Musk vs Musk 130, Ep14 Musk 112, Ep11 101, Ep2 101, Ep10 65, Ep3 61, Ep17 Neuralese 49, Ep7 47, Ep1 40, Ep8 35, Ep15 Bolloré 28, Ep4 27, Ep5 23, Ep9 6. Subs 4. Nothing near 10K.

## Production notes (Ep 19, 10 Dec 2026, researcher run 04:35 UTC)
- Wave: Fed hike 25 bp to 4-4.25% (Wed 9 Dec, Warsh, 12-0). 100K+: AP 430K, ABN Telugu 385K, Graham Stephan 345K, Pushkar 278K, ABC 163K, Tamil Thuli Short 631K. Top Shorts = Indian-language "will gold fall?" predictions.
- Angle (non-loan, per the halal rule): textbook says rate hike = gold down; gold fell to ~$3,726 minutes after, then closed ~+2% near $3,832 (>$100 swing), silver +4% — hike priced in, yields fell after Warsh spoke, Middle East tension. Asia 10 Dec back below $3,800.
- yt-dlp search (trend.py) WORKS again this run; yt-dlp channel listing returns view_count None -> use Zapier youtube_make_api_get_request videos?part=statistics (0 tasks) for views.
- Engine: added goldbar(), gchart(), chartframe() + gd* visuals. First draft was 56.7 s -> trimmed words to 51.9 s. Keep visuals clear of the caption band (y > cy+500 at 1080 width collides with captions).
- Uploaded 04:42 UTC, publish 06:00 UTC. Month total 19 uploads (38 Zapier tasks). Daily cap 2/2 for 10 Dec.
- Views 10 Dec 04:35 UTC: Ep13 Saylor 1218, Ep6 250, Ep16 Musk vs Musk 141, Ep12 140, Ep14 Musk 116, Ep11 101, Ep2 101, Ep10 65, Ep17 Neuralese 63, Ep3 62, Ep7 47, Ep1 40, Ep8 35, Ep15 Bolloré 28, Ep4 27, Ep5 23, Ep18 Huang $1 8, Ep9 6. Nothing near 10K.

## Views check (10 Dec 12:30 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Ep13 Saylor 1219, Ep6 250, Ep16 Musk vs Musk 152, Ep12 140, Ep14 Musk 118, Ep11 101, Ep2 101, Ep17 Neuralese 83, Ep10 65, Ep3 62, Ep7 47, Ep18 Huang $1 43, Ep1 40, Ep19 Gold 39, Ep8 35, Ep15 Bolloré 28, Ep4 27, Ep5 23, Ep9 6. Nothing near 10K.

## Views check (10 Dec 20:30 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1222, Bitcoin warning 250, Musk vs Musk 173, 24/7 market 140, Musk robots 118, Neuralese 105, Nvidia deadline 101, AI $1M math 101, Huang $1 73, Gold/Fed 68 (14.5 h), Quantum 65, AI "A" 62, Earthquake 47, AI bank lock 40, OpenAI burn 35, Bolloré 28, Buffett 27, Nvidia China 23, Jobs 6. Nothing near 10K.
- yt-dlp channel listing still gives view_count None; Zapier videos?part=statistics works (0 tasks).

## Production notes (Ep 20, 11 Dec 2026, researcher run 00:30 UTC)
- Wave: AI-linked attacks on state unemployment systems (began Fri 4 Dec; AP broke it Wed 9 Dec). 100K+ in 48 h: CNN 450K (10 Dec), BBC "Cyber attacks are exploding" 275K (9 Dec); Aaron Parnas Short 75K, TODAY 61K. The Lesson from Ep17 held: a single 450K CNN clip + a broad cyber wave = enough.
- Angle: why claims for the DEAD (nobody checks mail or complains) + bank/email swaps redirect payments; GAO pandemic UI fraud $100-135B as the prize; Labor Dept OIG criminal probe. AP named 9 states with sites down but said not all are confirmed linked -> showed numbered tiles, not state names.
- Engine: added tomb(), form(), mailbox() + u* visuals. First draft 56.5 s -> trimmed to 54.2 s. Zapier youtube_upload_video direct tool rejects tags as a string and has no connection_id -> use execute_zapier_write_action (YouTubeV4CLIAPI / upload_video / youtube_upload_video) with connection_id and tags as a list.
- Uploaded 00:40 UTC, publish 02:00 UTC. Month total 20 uploads (40 Zapier tasks). Daily 1/2 for 11 Dec.
- Views 11 Dec 00:30 UTC: Saylor 1222, Bitcoin warning 250, Musk vs Musk 173, 24/7 market 140, Musk robots 118, Neuralese 108, Nvidia deadline 101, AI $1M math 101, Huang $1 91, Gold/Fed 71, Quantum 65, AI "A" 63, Earthquake 47, AI bank lock 40, OpenAI burn 35, Bolloré 28, Buffett 27, Nvidia China 23, Jobs 6. Nothing near 10K.
- Skipped: "bank failure" (Fox Business 1.1M) = United Fidelity failed 27 Nov (old) + interest-bank topic. Terence Tao/Claude proof (Daily Show 492K, 10 Dec) = core story 6 Dec (old) and AI-math did 101 views before.

## Production notes (Ep 21, 11 Dec 2026, researcher run 04:30 UTC)
- Wave: Dow -1,586.58 (-3.1%) Thu 10 Dec on CPI 3.7% + Fed hike + AI financing fears. 100K+: MS NOW "Dow PLUNGES on A.I." 197K, CNBC "Stocks sharply lower following CPI" 179K, MS NOW live 147K, Markus Koch (Nscale) 103K. No strong Shorts on it.
- Angle: Nscale (Nvidia-backed) "managed ramp-down" of 8-GW Monarch site in West Virginia for Anthropic (up to $45B); H1 2026 loss $1.02B on $140.6M revenue (>$7 lost per $1), $8B+ debt; "a $45B promise is not $45B in the bank". Facts: TechCrunch, Quartz, The Register, AP.
- Engine: added dcenter(), crane(), bigmoney() + ns* visuals. Anton lacks ≈ too (used words). Crane jib must point left when the crane sits on the right (it went off-frame). First draft 58.2 s -> trimmed to 54.1 s.
- Uploaded 04:39 UTC, publish 06:00 UTC. Month total 21 uploads (42 Zapier tasks). Daily cap 2/2 for 11 Dec.
- Views 11 Dec 04:35 UTC (YouTube API): Saylor 1222, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Musk robots 118, Neuralese 114, Huang $1 104, Nvidia deadline 101, AI $1M math 101, Gold/Fed 91, Quantum 65, AI "A" 63, Earthquake 47, AI bank lock 40, OpenAI burn 35, Bolloré 28, Buffett 27, Nvidia China 23, Jobs 6, Dead claims 4 (2.5 h). Nothing near 10K.

## Views check (11 Dec 08:35 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1222, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Neuralese 121, Musk robots 118, Huang $1 108, Gold/Fed 107, Nvidia deadline 101, AI $1M math 101, Quantum 65, AI "A" 63, Earthquake 47, AI bank lock 40, OpenAI burn 35, Bolloré 28, Buffett 27, Nvidia China 23, Nscale 11 (2.5 h), Dead claims 9 (6.5 h), Jobs 6. Nothing near 10K.

## Views check (11 Dec 12:35 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1222, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Neuralese 121, Musk robots 118, Huang $1 113, Gold/Fed 109, Nvidia deadline 101, AI $1M math 101, Quantum 65, AI "A" 63, Earthquake 47, AI bank lock 40, OpenAI burn 35, Bolloré 28, Buffett 27, Nvidia China 23, Dead claims 16 (10.5 h), Nscale 14 (6.5 h), Jobs 6. Nothing near 10K.

## Views check (11 Dec 20:35 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1222, Bitcoin warning 250, 24/7 market 140, Neuralese 123, Huang $1 122, Gold/Fed 117, Nvidia deadline 101, Quantum 65, AI "A" 63, Earthquake 47, AI bank lock 40, Bolloré 28, Buffett 27, Nscale 26 (14.5 h); 7 others not fetched (yt-dlp gaps, all < 200 earlier). Nothing near 10K.

## Production notes (Ep 22, 12 Dec 2026, researcher run 00:30 UTC)
- Wave: passport leaks. Eaton Zveare (Black Hat Europe, 10 Dec) exposed border/visa systems of Nigeria, Ghana, Ethiopia, Zambia, Sri Lanka, Fiji -> passports of Bill Gates, Sam Altman, royals. 100K+: CNN 295K (11 Dec), plus Changi Airport 1.7M-passenger breach (announced 10 Dec): 7NEWS 212K, CNA 165K; BBC 96K. Best Short ~3.5K (Firstpost) -> Shorts gap. Treated both leaks as one "passport leak" wave.
- Angle: "no US system was hacked" — your passport is copied by every country you visit (visa forms, arrival records); only as safe as the weakest website. Billionaire names as hook (no photos), numbers only where 2 sources agree (Nigeria ~2.5M, Ghana 1.5M, Ethiopia 1.3M); Fiji OTP-in-response and Zambia "John" 87K were single-source -> left out.
- Engine: added passport(), datapage() + pp* visuals. Hook now shows all cover elements at t=0. First draft 57.6 s -> trimmed to 53.2 s.
- Uploaded 00:40 UTC, publish 02:00 UTC. Month total 22 uploads (44 Zapier tasks). Daily 1/2 for 12 Dec.
- Views 12 Dec 00:40 UTC (YouTube API): Saylor 1222, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Neuralese 123, Huang $1 122, Musk robots 118, Gold/Fed 117, Nvidia deadline 101, AI $1M math 101, Quantum 65, AI "A" 63, Earthquake 47, AI bank lock 40, OpenAI burn 35, Nscale 29, Bolloré 28, Buffett 27, Nvidia China 23, Dead claims 19, Jobs 6. Subs 6. Nothing near 10K.

## Production notes (Ep 23, 12 Dec 2026, researcher run 04:30 UTC)
- Wave: OpenAI GPT-6.3 Astra launched Fri 11 Dec. 100K+ in < 12 h: OpenAI "Introducing" 662K, Theo 218K, OpenAI "made this video" 202K, Arena 114K, Nick Saraev 112K, Matthew Berman 103K. Shorts/videos are reviews; no money angle.
- Angle: same per-token price as Anthropic's Fable 5.2 ($8 in / $40 out) but Terminal-Bench 4.1 $4.40 vs $49.98 per task (OpenAI's own table; "a tenth" per StockAnalysis) -> "compare price per job, not per token". Plus 3x usage same price, Persistent mode hours/>1 day, catch: own tests + did more than asked in some evals.
- Skipped: Nvidia/Huang scandal (story from 2 Dec, political, Nvidia done 3x); Ledger drain (only 1 video at 100K+).
- Tooling: yt-dlp search API (trend.py/dhoond.py) returned 403 and per-video yt-dlp hit "Sign in to confirm you're not a bot" this run. Workaround: curl the youtube.com/results page and parse ytInitialData (sp=CAMSAggC/CAMSAggD work). Views check not possible this run.
- Engine: added receipt(), tokrow() + ga* visuals. Cover ≤4 words fixed ("SAME PRICE. 1/10 BILL?"). 53.6 s first draft.
- Uploaded 04:41 UTC, publish 06:00 UTC. Month total 23 uploads (46 Zapier tasks). Daily cap 2/2 for 12 Dec.

## Views check (12 Dec 08:35 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 124, Neuralese 123, Gold/Fed 119, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, AI bank lock 40, Nscale 38, OpenAI burn 35, Bolloré 28, Buffett 27, Passport 23 (6.5 h), Nvidia China 23, Dead claims 21, Jobs 6, Astra 3 (2.5 h). Nothing near 10K.
- Tooling: yt-dlp --flat-playlist gives no view_count now; `curl -s -H "Accept-Language: en-US" https://www.youtube.com/@ViralDecodedTV/shorts | grep -oE '"accessibilityText":"[^"]{0,160}views[^"]{0,40}"'` works for all Shorts' views.

## Views check (12 Dec 12:31 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 124, Neuralese 123, Gold/Fed 119, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Data center 40, AI bank lock 40, OpenAI burn 35, Bolloré 28, Buffett 27, Astra 26 (6.5 h), Passport 23 (10.5 h), Nvidia China 23, Dead claims 21, Jobs 6. Nothing near 10K.

## Views check (12 Dec 16:31 UTC, researcher run; daily cap 2/2 reached, nothing made)
- Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 124, Neuralese 123, Gold/Fed 119, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Data center 41, AI bank lock 40, OpenAI burn 35, Astra 32 (10.5 h), Passport 29 (14.5 h), Bolloré 28, Buffett 27, Nvidia China 23, Dead claims 22, Jobs 6. Nothing near 10K.

## Views check (12 Dec 20:31 UTC, researcher run; daily cap 2/2 reached, nothing made)
- yt-dlp 2026.12.06 returned no view counts (flat playlist = None, per-video = player error). Last known: Saylor 1.2K, rest < 300. Nothing near 10K expected.

## Production notes (Ep 24, 13 Dec 2026, researcher run 00:31 UTC)
- Wave: oil -6% on Fri 11 Dec (Brent -$5.41 to $84.77, lowest since Aug; Iran war risk premium fading). 100K+ < 48 h: Biz Tak 156K, Geo News 156K, MoneyControl Hindi 100K (+ Fox 57K, SAMAA 52K). Best Short ~8K (Geo headline) -> no "what does it mean for me" Short.
- Angle: pump math. EIA rule $1/bbl ≈ 2.4 cents/gal -> $5 = 12 cents, $1.80 per 15-gal tank; crude ≈ half of pump price; rockets & feathers; AAA $4.20 (30 Oct) -> $3.46 (10 Dec); catch: war not over. Kept politics out (no names).
- Checked and dropped: "pump hasn't caught up" — false this time (Brent -$33 since 30 Oct ≈ 79 cents by the rule, pump already -74 cents).
- Skipped: Microsoft/Brad Smith 60-day cyber warning (CNN 2.9M but only 1 video at 100K+, story ~3 days old); MKBHD Cybercab bet (7 d old); AI-breaks-Bitcoin (6 d old, covered).
- Engine: barrel(), pump(), rocket(), feather() + oi* visuals. 47.6 s.
- Uploaded 00:41 UTC, publish 02:00 UTC. Month total 24 uploads (48 Zapier tasks). Daily 1/2 for 13 Dec. Note: API echoed publicStatsViewable true despite "false".
- Views 13 Dec 00:35 UTC: Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 124, Neuralese 123, Gold/Fed 119, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Data center 41, AI bank lock 40, Astra 36, Passport 35, OpenAI burn 35, Bolloré 28, Dead claims 28, Buffett 27, Nvidia China 23, Jobs 6. Subs 6. Nothing near 10K.

## Researcher run 13 Dec 04:31 UTC — no wave, nothing made (daily 1/2, month 24 uploads)
- Views: Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 125, Neuralese 123, Gold/Fed 120, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Data center 41, AI bank lock 40, Astra 39, Passport 35, OpenAI burn 35, Bolloré 28, Dead claims 28, Buffett 27, Nvidia China 23, Jobs 6, Oil 2 (2.5 h). Nothing near 10K.
- Checked & skipped: Maryland AI-cyberattack state of emergency (MBC 446K/337K, NBC4 156K, FOX5 117K) = same wave as Ep20 (covered, 28 views); Nvidia hair-dryer smuggling / Alice Huang (CNN 706K recap, core story 4-5 d old, Nvidia covered 3x); DeepSeek $250B IPO / OpenAI valuation (no video at 100K+); Serbia factory blast (tragedy, off-niche); Denise Coates $311M beach buy (Forbes 41K only).
- Tooling: curl results page + ytInitialData parse (scratch yts.py) works for search; yt-dlp still no view counts.

## Researcher run 13 Dec 08:31 UTC — no wave, nothing made (daily 1/2, month 24 uploads)
- Views: Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 125, Neuralese 123, Gold/Fed 120, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Data center 41, AI bank lock 40, Astra 39, Passport 35, OpenAI burn 35, Bolloré 28, Dead claims 28, Buffett 27, Nvidia China 23, Jobs 6, Oil 4 (6.5 h). Nothing near 10K.
- Checked & skipped: Cybercab Miami $5 rides + Musk/MKBHD haircut bet (Casterline Short 702K, Damage Report 362K; rides began 10 Dec = >48 h, bet ~7 d old, and a wager is not a clean halal angle); Kai Cenat $125M Amazon deal (best 80K); AI-debt crisis selloff (10 Dec, same wave as Ep21); SpaceX "cancelling Falcon 9" + NASA Roman first images (only 1 video at 100K+ each); OYO IPO (India-only).

## Production notes (Ep 25, researcher run 13 Dec 12:31 UTC)
- Wave: Principal Financial 401(k) lockout (systems offline since 3 Dec, went viral 11-12 Dec). 100K+ < 48 h: CNN 654K, Neal K. Shah 278K, Ox Talks 160K (+ Negocios 93K). Top Shorts on it ~10K (KMOV) -> gap for a calm "what it means + what to do" Short; long videos lean conspiracy ("greatest theft").
- Angle: "still invested = still moves" (S&P -3.2% week to 11 Dec while savers couldn't act) + lawsuit (blocked switch to safer fund) + don't cash out (10% penalty <59 1/2) + save statement / check every number. Loop "Because right now... 11 million Americans".
- Engine: acct() + pr* visuals. 54.5 s (long end; aim shorter next time). TTS read "401(k)" correctly.
- Uploaded 12:39 UTC, publish 14:00 UTC (video s3yJK5C7Xw8). Month total 25 uploads (50 Zapier tasks). Daily 2/2 for 13 Dec. API again echoed publicStatsViewable true.
- Views 13 Dec 12:35 UTC: Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 125, Neuralese 123, Gold/Fed 120, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Astra 41, Data center 41, AI bank lock 40, Passport 35, OpenAI burn 35, Bolloré 28, Dead claims 28, Buffett 27, Nvidia China 23, Jobs 6, Oil 5. Subs 6.
- Also checked: Amodei TIME Person of the Year (10 Dec, >48 h); Anthropic into Nasdaq-100 (no video at 100K); Ryanair 500K breach (only 1 at 100K+); Netanyahu ouster/oil (political, oil covered in Ep24).
- Tooling: dhoond.py broken (yt-dlp "ytsearchdate" unsupported); curl results page + ytInitialData parse works (sp=CAMSAggD this week by views, EgIYAQ%3D%3D = Shorts).

## Researcher run 13 Dec 16:31 UTC — daily cap 2/2 reached, nothing made (month 25 uploads)
- Views: Saylor 1.2K, Bitcoin warning 250, Musk vs Musk 184, 24/7 market 140, Huang $1 125, Neuralese 123, Gold/Fed 120, Musk robots 118, Nvidia deadline 101, Quantum 65, AI "A" 64, Earthquake 47, Astra 41, Data center 41, AI bank lock 40, Passport 35, OpenAI burn 35, Bolloré 28, Dead claims 28, Buffett 27, Nvidia China 23, Jobs 6, Oil 5 (14.5 h), 401(k) 5 (2.5 h). Subs 6. Nothing near 10K.
- Note: new Shorts (Oil, 401k) stall at ~5 views — the feed is not testing them; consider fewer, stronger uploads.
