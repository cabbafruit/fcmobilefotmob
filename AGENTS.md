# FC Tracker batch workflow

## Assess the impact of every change

Before editing, trace the requested behavior through the relevant code, data and instructions. Make routine decisions independently and complete all affected work in the same task. Respect explicit scope limits. Ask only when a consequential choice cannot be resolved from the project or needs authorization.

- Check event definitions and evidence, validation, stored fields, derived metrics, ratings and team totals, live and offline UI, exports, rebuilds, tests and documentation. Update affected parts together.
- For each new or changed stat, decide whether and how it affects ratings, related stats, denominators and historical comparisons. Check for double counting and distinguish missing data from zero. Explain significant decisions, including why a metric stays display-only when relevant.
- Preserve reviewed records and historical results by default. Make version and migration choices explicit so rebuilding the same inputs reproduces the intended result.
- Verify the changed behavior and relevant unaffected cases with focused tests. Prefer synthetic fixtures for logic changes. Check both delivery modes when applicable. Report material assumptions, remaining limitations and anything unverified.

For every new match analysis, read and follow [ANALYSIS_PROMPT.md](ANALYSIS_PROMPT.md) for event definitions, evidence checks and final verification.

When asked to analyze new games, run `python3 tracker.py --prepare --jobs 3 --brief` from this checkout. The default recording folder is ~/Downloads/FC recordings. Pass --folder for another location. Each unique new video gets a SHA-256 directory under .review with 12-second sheets, three columns at one frame per second. Review new recordings in parallel when requested, assigning each worker a separate directory. Never commit raw videos or .review.

Use the sheets to locate plays. Inspect the original at higher frequency with FFmpeg for player identification, contacts, clock, substitutions, shots, lineups and final score. Flag ambiguity. Never infer a score or roster from a filename. For each reviewed game prepare match.json, roster.csv and events.txt in its review directory, following matches/game-1. Use actual recording time from ffprobe, full digest as sha256, team names in scoreboard order, and formation lines from goalkeeper forward, left to right from that team's perspective. Only include observed players. Use a unique single alphanumeric character per player. Roles are in ratings.py. Omit unavailable optional fields including portraits, frames, goalCards, stills, notes and goalMinutes. Set frames true only with a matching frames.js containing window.loadFrames("slug", map) of base64 JPEGs by six-fps frame index. Keep score and half in home, away order.

Each event row starts with video seconds, clock MM:SS (optional +2), player code, contacts.boxContacts, then space-separated tags. Start a note with uppercase or ~ for review. Use pX for a pass to X, miss for incomplete, line/third/long modifiers, throw:X, release, carry, int, rec, block, clear, off, save, air:X, win:X, beat:X, foulby:X, sub:X. Pair lost:X or fail:X with tackle:Y at the same time. Shots use outcome:depth:offset:body:pressure:placement:pace with metres, goal/saved/blocked/wood/wide, head/foot/pen, binary pressure and pace, placement 0–1. Record saves separately. Keep chronological order. Review against the original score and highlights.

Move each completed record into matches/<lowercase-slug> with its own unique slug. Run node export.mjs once after merging all workers. Resolve validation errors using the footage. Verify each score, roster, player ratings and event totals. Commit reviewed records, exports and Matches.html together when requested.

## Consistent saves and rebuilds

Use matches/game-1 as the file and feature reference for every game, including fast reviews. Keep one matches/<slug>/ folder per recording digest. Rebuild from its existing match.json, roster.csv and events.txt without reanalyzing or renaming it unless requested. Always support both the Node website and offline archive from these same records and shared templates.

For new games or changed event times, record verified six-fps still indices in match.json (Home XI, Away XI, substitutions and full time where visible), goalCards in scoring order and goalMinutes. Run `python3 build_evidence.py matches/<slug> "<recording>"` before export. Keep lineup stills as evidence. Use the shared player registry for faces. Never copy another game's evidence. Preserve existing evidence on ordinary rebuilds.

Run `node export.mjs` after merging. Compare the saved file set against Game 1. Check match.json, roster.csv, events.txt, players.csv, events.csv, report.html, frames.js, shared portraits (legacy home.jpg and away.jpg only for older records), the Matches.html entry, and every event preview and still reference. Fix missing outputs before reporting completion. If footage lacks a feature, omit unsupported fields and explicitly report the exception. Never silently switch formats or skip available evidence to save time.

For all new games follow sections 8 and 9 of ANALYSIS_PROMPT.md for goalkeeper events, the 16-stat keeper panel and nine extra CSV columns. Preserve the original Games 1 and 2 ratings and CSV schemas on rebuild. Show the keeper panel on all reports with dashes for untracked actions. Use synthetic keeper events for regression tests.

## Automated review steps

Use the compact preparation queue and each .review/<digest>/source.json for the filename, SHA-256, creation time and duration. Investigate missing timestamps. Never use file modification time as recording time. Batch close decisions with `python3 inspect_play.py "<video>" 23.25 48.83` (replace sample seconds). Use `--crop width:height:x:y` for detail and `--fps 10` for wider context. Default sheets contain up to 20 consecutive source frames. Centering uses average frame rate, so inspect adjacent intervals for variable-rate recordings.

Use the audit summary from node export.mjs for programmatic checks. Investigate errors, warnings and flagged seconds. Avoid dumping historical match JSON or rechecking arithmetic by hand. Still verify identities, actions, scoring decisions, shared player identities and visual evidence against footage.

## Shared player portraits

Use players/registry.json for stable identities across teams and matches. Resolve aliases locally first. Pin ambiguous names with match.json playerIds by roster code. Verify new identities against FIFA Index, including nationality and position. Store the profile source and a direct https://images.fifaindex.com/<edition>/players/<number>.webp URL once per player. Omit photo when uncertain. Keep match roles and stats independent of the registry.

Link only. Never download, crop or cache portrait files in the project. Live and exported reports load remote images on demand, try PNG if WebP fails, and display the position when unavailable. Browser caching is automatic. Preserve original match evidence separately. Re-export after changing the registry.
