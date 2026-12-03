# ViralDecoded — daily runbook (for Claude)

Channel: ViralDecoded (@ViralDecodedTV), YouTube. Owner talks Roman Urdu; everything on the channel is English.
Owner handed the channel to Claude for a 30-day test (1 Dec – 31 Dec 2026). Other channels' Zapier work is paused,
so Zapier's ~100 free tasks/month belong to this channel.

## Owner rules (do NOT ask him; decide yourself)
- Decide topic, script, visuals, title, thumbnail and upload time yourself. Upload WITHOUT asking.
  Ask the owner only for things only he can do (login, new connection, money, setting profile photo/banner).
- Topics only from what is viral on YouTube in the last 24–48 h, matched to high-RPM niches
  (technology, AI, money/finance, business, science, how it works, software/gadgets). US/UK/CA/AU audience,
  US examples and units (dollars, miles).
- HALAL ONLY: no gambling/betting, alcohol, pork, interest-based banks/loans/credit cards as a product, nothing indecent.
  When unsure, skip the topic.
- 100% original: own script, own code-drawn visuals (vd/kit/engine.py), free Microsoft Andrew voice
  (edge-tts en-US-AndrewNeural, +8%), word-by-word captions. No clips, stock footage, real people's photos or logos.
- Check every number/fact with web search in the same run. Description ends with "Sources: ..." (names, not URLs).
- At most ONE strong video per day. No upload is better than a weak upload.

## Quality gate (every video, before upload)
Score 1–10: hook (first 1–2 s), topic (really viral now + better angle), retention (new visual/idea every 3–5 s),
visuals, voice, script (payoff at end), title (<60 chars, curiosity, true), thumbnail/cover (readable tiny, ≤4 words),
competition (as good as the top viral video on the topic — be honest), loop (Shorts: end flows into start).
Any score < 8 → fix and re-check. Still < 8 after 2 fixes → cancel (status "cancelled" + reason), no upload.

## Format strategy (30-day test)
- Default: 1 Short/day (9:16, 35–55 s), built with `python3 vd/kit/engine.py <spec.py> SHORT <outdir>`.
- Long video (16:9, 5–10 min, `LONG`, + 1280x720 thumbnail via thumb.py) ONLY when a Short topic got traction
  (≥ 20K views in 48 h) or the topic clearly has long-form demand where we can beat the top video.
- Upload time: publish_at = 23:30 UTC (6:30 pm US Eastern) on the publish day.
- Success test on day 30: any Short ≥ 50K views or channel ≥ 500 subscribers → keep and scale. Otherwise stop.

## Researcher mode (owner's rule, 3 Dec 2026) — overrides "1 Short/day" and the fixed 23:30 slot
The task runs every 4 hours. Each run = a researcher: catch a wave the moment it breaks and ship fast.
- Wave test (all must hold): topic is < 48 h old; at least 2 videos/Shorts on it already have 100K+ views
  (trend.py CAMSAggC/CAMSAggD); halal + fits a niche (money/billionaires/business first, then AI/tech/science);
  we have an angle the top Shorts don't. No wave → no video this run (report nothing, stay quiet).
- Ship: make the Short, quality gate as usual, upload with publish_at = next full hour that is ≥ 30 min away
  (no waiting for 23:30). Max 2 uploads per UTC day; keep ≥ 2 h between publishes.
- Zapier budget: count uploads this month in queue.json (2 tasks each). Stop uploading at 44 uploads/month.
- Niche priority from 3 Dec: "money stories" (billionaires, companies, paydays, prices) — Ep4 Buffett was the pivot.
- Day-7 check (8 Dec): if no Short has 5K views, switch the lead niche again.
- Only notify the owner when something shipped, a Short crossed 10K views, or something failed.

## Daily run
1. `bash claude-toolkit/setup.sh`; `pip install -q --break-system-packages edge-tts pycairo numpy`.
   Read /throttle.json: if now (UTC) < blocked_until → no Zapier uploads this run (still make the video, keep it "ready").
2. Upload "ready" items in vd/queue.json (earliest first). Host: `git add -f vd/up/<file>.mp4`, commit, push;
   file_url = https://raw.githubusercontent.com/utsyehai5-dot/inside60-videos/<commit-sha>/vd/up/<file>.mp4
   (SHA link keeps working after the file is deleted). If publish_at is in the past, set it to today 23:30 UTC
   (or tomorrow if that is < 2 h away).
   Zapier: selected_api YouTubeV4CLIAPI, tool youtube_upload_video, action upload_video,
   connection_id `021843dd-902e-85c7-b3e2-1fa2ee5c2627` (= ViralDecoded, "YouTube #3" — NEVER the other two).
   Params: title, description, tags, video=file_url, privacy_status "private", publish_at, made_for_kids false,
   public_stats_viewable "false" (owner wants like counts hidden), category_id "28", default_language "en",
   default_audio_language "en"; long videos also thumbnail=<raw url of 1280x720 jpg> (needs phone-verified channel;
   if it fails, upload without and note it). One call = 2 Zapier tasks. Never retry a throttled upload:
   set /throttle.json blocked_until = next 08:15 UTC, push, stop uploading.
   After success: status "done", video_id, uploaded_on, file_url; `git rm` the mp4; commit queue; push.
3. Stats (free): views with `yt-dlp --flat-playlist -J https://www.youtube.com/@ViralDecodedTV/shorts` (and /videos).
   Every 3rd day only (saves Zapier tasks): one Zapier youtube_get_report (connection above) for avg view duration
   and CTR of all videos. For each video 48 h+ old, add a row to vd/LESSONS.md (views, avg duration, CTR, lesson).
   Read LESSONS.md before choosing today's topic and apply its lessons.
4. Research: `python3 vd/kit/trend.py "<query>" CAMSAggC 12` (today, by views) and `CAMSAggD` (this week) for
   queries like news, AI, tech, money, explained, science, plus specific candidates. Pick the best halal, high-RPM topic
   with a clear angle better than the top video. Verify the story with 3–6 web searches (what changed THIS week).
5. Write vd/ep/<epNNN-slug>/spec.py (SHORT list, ~110–130 words, 8–10 beats; beat 1 = hook visual + question,
   last beat loops into the first). Add visuals to engine.py when needed (keep the palette; no glyphs Anton lacks:
   ✓ ✗ ≠ ₿). Preview with `--frames`, look at them (Read), fix, then render. Check first frame, mid frames, audio.
6. Score card → queue item (status "ready", publish_at = 23:30 UTC on the first day from today that has no other
   queued/uploaded video; one video per day) → upload as in step 2.
7. Report to the owner in Roman Urdu, short: what was uploaded (link https://youtube.com/shorts/<id>), views of
   earlier videos, what was learned, a tiny score card, and end with "Mukhtasar:". Never claim an upload that did
   not happen. If Zapier is out of tasks, say so plainly.
