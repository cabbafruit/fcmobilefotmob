# FC Tracker batch workflow

## Assess the impact of every change

Before editing, trace the requested behavior through the relevant code, data and instructions. Make routine decisions independently and complete all affected work in the same task. Respect explicit scope limits. Ask only when a consequential choice cannot be resolved from the project or needs authorization.

- Check event definitions and evidence, validation, stored fields, derived metrics, ratings and team totals, live and offline UI, exports, rebuilds, tests and documentation. Update affected parts together.
- For each new or changed stat, decide whether and how it affects ratings, related stats, denominators and historical comparisons. Check for double counting and distinguish missing data from zero. Explain significant decisions, including why a metric stays display-only when relevant.
- Preserve reviewed records and historical results by default. Make version and migration choices explicit so rebuilding the same inputs reproduces the intended result.
- Verify the changed behavior and relevant unaffected cases with focused tests. Prefer synthetic fixtures for logic changes. Check both delivery modes when applicable. Report material assumptions, remaining limitations and anything unverified.

For every new match analysis, read and follow [ANALYSIS_PROMPT.md](ANALYSIS_PROMPT.md) for event definitions, evidence checks and final verification.

Use Astra’s native video analyzer (get_metadata then video_view) for every review, including close calls. Never use FFmpeg, ffprobe, contact sheets, inspect_play.py or exported previews for analysis. If native review fails, report the blocker without switching analyzers.

Run `python3 tracker.py --prepare --jobs 3 --brief` in this checkout. Use --folder PATH to override ~/Downloads/FC recordings. Read parts from .review/<digest>/source.json. Files over 512 MiB are automatically split with Apple AVFoundation without re-encoding. For split recordings, launch one independent subagent per part in parallel, batching only when slots are full. Give each worker its path, start, end and these review rules. Workers use native video_view, reuse the source reference and return observed events, clock, lineup and uncertainty with original video seconds (part.start + local seconds). Never write shared match files from workers. The coordinator checks both sides of boundaries for possession, assists, substitutions and duplicates, then merges once using the original SHA-256, filename and recording time. Never commit clips, originals or .review.

Flag ambiguity. Never infer a score or roster from a filename. For each reviewed game prepare match.json, roster.csv and events.txt in its review directory, following matches/game-1. Use actual recording time from the original metadata, full digest as sha256, team names in scoreboard order, and formation lines from goalkeeper forward, left to right from that team's perspective. Only include observed players. Use a unique single alphanumeric character per player. Roles are in ratings.py. Omit unavailable optional fields including portraits, frames, goalCards, stills, notes and goalMinutes. Set frames true only with a matching frames.js containing window.loadFrames("slug", map) of base64 JPEGs by six-fps frame index. Keep score and half in home, away order.

Each event row starts with video seconds, clock MM:SS (optional +2), player code, contacts.boxContacts, then space-separated tags. Start a note with uppercase or ~ for review. Use pX for a pass to X, miss for incomplete, line/third/long modifiers, throw:X, release, carry, int, rec, block, clear, off, save, air:X, win:X, beat:X, foulby:X, sub:X. Pair lost:X or fail:X with tackle:Y at the same time. Shots use outcome:depth:offset:body:pressure:placement:pace with metres, goal/saved/blocked/wood/wide, head/foot/pen, binary pressure and pace, placement 0–1. Record saves separately. Keep chronological order. Review against the original score and highlights.

Move each completed record into matches/<lowercase-slug> with its own unique slug. Run node export.mjs once after merging all workers. Resolve validation errors using the footage. Verify each score, roster, player ratings and event totals. Commit reviewed records, exports and Matches.html together when requested.

## Consistent saves and rebuilds

Use matches/game-1 as the file and feature reference for every game, including fast reviews. Keep one matches/<slug>/ folder per recording digest. Rebuild from its existing match.json, roster.csv and events.txt without reanalyzing or renaming it unless requested. Always support both the Node website and offline archive from these same records and shared templates.

For new games or changed event times, record verified six-fps still indices in match.json (Home XI, Away XI, substitutions and full time where visible), goalCards in scoring order and goalMinutes. Keep analysis separate from website image packaging. Run `python3 build_evidence.py matches/<slug> "<recording>"` to list missing indices. Collect those frames with video_view at index/6 seconds minus the part start, batch nearby requests and check returned timestamps. Mask private notifications before saving. Convert PNGs with sips and save JPEGs as .review/<digest>/native-frames/<index>.jpg. Rerun the command to package them with existing verified previews. Keep lineup stills as evidence. Use the shared player registry for faces. Never copy another game's evidence. Preserve existing evidence on ordinary rebuilds.

Run `node export.mjs` after merging. Compare the saved file set against Game 1. Check match.json, roster.csv, events.txt, players.csv, events.csv, report.html, frames.js, shared portraits (legacy home.jpg and away.jpg only for older records), the Matches.html entry, and every event preview and still reference. Fix missing outputs before reporting completion. If footage lacks a feature, omit unsupported fields and explicitly report the exception. Never silently switch formats or skip available evidence to save time.

For all new games follow sections 8 and 9 of ANALYSIS_PROMPT.md for goalkeeper events, the 16-stat keeper panel and nine extra CSV columns. Apply the current rating model to every game on rebuild. Preserve the original Games 1 and 2 CSV schemas and omit untracked keeper details from their rating breakdowns. Show the keeper panel on all reports with dashes for untracked actions. Use synthetic keeper events for regression tests.

## Automated review steps

Verify source.json against the original. Investigate missing timestamps. Never use modification time. Use sparse native windows for navigation and dense native windows around contacts.

Use the audit summary from node export.mjs for programmatic checks. Investigate errors, warnings and flagged seconds. Avoid dumping historical match JSON or rechecking arithmetic by hand. Still verify identities, actions, scoring decisions, shared player identities and visual evidence against footage.

## Shared player portraits

Use players/registry.json for stable identities across teams and matches. Resolve aliases locally first. Pin ambiguous names with match.json playerIds by roster code. Verify new identities against FIFA Index, including nationality and position. Store the profile source and a direct https://images.fifaindex.com/<edition>/players/<number>.webp URL once per player. Omit photo when uncertain. Keep match roles and stats independent of the registry.

Link only. Never download, crop or cache portrait files in the project. Reports load images on demand and fall back to older editions or the position automatically. Store the newest edition that has the photo unless the user picks one. Browser caching is automatic. Preserve original match evidence separately. Re-export after changing the registry.

For every future game apply sections 3A and 5A of ANALYSIS_PROMPT.md in every review and split-part worker brief, including reviewVersion 5, carry progress, cross, goalline, lastman and penwon modifiers and verification of big chances created and penalty saves.
