# FC Tracker

Open Matches.html directly, or run `node server.mjs` and visit http://127.0.0.1:4173. Requires Node 20+, Python 3.10+, and macOS with Swift and AVFoundation for video preparation. No npm packages required.

Drop recordings into ~/Downloads/FC recordings and ask Astra in this checkout to “Analyze all new recordings in parallel and update Matches.” See AGENTS.md for the ingestion procedure. Refresh the Node homepage to see pending videos. Duplicate content is skipped. Only reviewed event records produce stats. Run `node export.mjs` to refresh offline pages and CSVs. Both commands accept --folder PATH.

All matches use rating model v5 in ratings.py, with a 6.0 starting score and role-specific weights applied to observed actions. Older recordings contribute the goalkeeper details available in their reviewed records. Player panels explain each contribution. Team ratings average rated starters. Touch share measures observed contacts. Momentum summarizes final-third entries, box touches and xG. The original Game 1 evidence loads from frames.js. Select the original video for local playback.

## Efficient review

Use Astra’s native video analyzer (get_metadata then video_view) for every review, including close calls. Never use FFmpeg, ffprobe, contact sheets, inspect_play.py or exported previews for analysis. If native review fails, report the blocker without switching analyzers.

Run `python3 tracker.py --prepare --jobs 3 --brief` in this checkout. Use --folder PATH to override ~/Downloads/FC recordings. Read parts from .review/<digest>/source.json. Files over 512 MiB are automatically split with Apple AVFoundation without re-encoding. For split recordings, launch one independent subagent per part in parallel, batching only when slots are full. Give each worker its path, start, end and these review rules. Workers use native video_view, reuse the source reference and return observed events, clock, lineup and uncertainty with original video seconds (part.start + local seconds). Never write shared match files from workers. The coordinator checks both sides of boundaries for possession, assists, substitutions and duplicates, then merges once using the original SHA-256, filename and recording time. Never commit clips, originals or .review.

After evidence generation, `node export.mjs` checks frame references, JPEG markers, goal metadata counts, touch totals and rating ranges before writing HTML. It prints a summary per match. Missing optional evidence is flagged for review. Visual attribution, play intent and actual image content still require review.

## Shared player portraits

Use players/registry.json for stable identities across teams and matches. Resolve aliases locally first. Pin ambiguous names with match.json playerIds by roster code. Verify new identities against FIFA Index, including nationality and position. Store the profile source and a direct https://images.fifaindex.com/<edition>/players/<number>.webp URL once per player. Omit photo when uncertain. Keep match roles and stats independent of the registry.

Link only. Never download, crop or cache portrait files in the project. Live and exported reports load remote images on demand, try PNG if WebP fails, then step back one edition at a time (FC 27, FC 26, … FC 24, FIFA 23, … FIFA 15) with the same player number, and display the position when none is available. Store the newest edition that has the photo unless the user picks a specific edition. Browser caching is automatic. Preserve original match evidence separately. Re-export after changing the registry.

## Lineup display

Every report, live and exported, renders from app/report.html, so new games need no per-game styling. Rating badges are green from 7.0, orange from 5.0 to 6.9 and red at 4.9 or below, judged on the displayed one-decimal value. Exactly one player per game is man of the match, shown in blue with a star: the highest displayed rating, ties broken by the exact rating (6 plus the unrounded parts), then goals plus assists. Goals and assists use the embedded ball and cleat images, one per contribution. Starters who were substituted off show a red arrow with the minute (game clock minute plus one). Keep the green pitch, which turns vertical below 700 px wide.

Rating v5 rebuilds all matches. Before role weighting, non-penalty goals contribute 1.20 before xG and execution adjustments. Converted penalties earn 0.50 plus the existing penalty residual. Flat bonuses are 0.80 per assist, 0.45 per big chance created, 1.00 per goal-line clearance, 0.70 per last-man tackle and 0.75 per penalty won. Creation and conversion can both earn credit on the same pass. Keeper difficulty adds the higher of 0.85 per saved penalty and 0.35 per diving stop on each save before keeper weighting. See ANALYSIS_PROMPT.md for coverage and event rules.

Version 5 uses the five categories in [Sofascore’s explanation](https://www.sofascore.com/news/sofascore-rating-breakdown-what-goes-into-calculations) for presentation. The weights are local estimates. Shooting includes box involvement and offsides, passing includes creation, dribbling includes penalties won, defending includes duels and penalties conceded, and goalkeeping includes keeper-specific actions. The detailed list explains the same totals before clamping.

Short completions earn 0.012 (0.010 for keepers). Completed line breaks earn an extra 0.10, otherwise a final-third entry earns 0.06. Creation adds 0.05 per chance plus 0.45 times xA before role weighting alongside the flat bonuses above. Progressive carries earn 0.09 each up to 0.36 before carrying weights. Conceding a penalty costs an additional 0.65. Older records retain missing values for unreviewed actions.
