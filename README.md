# FC Tracker

Open Matches.html directly, or run `node server.mjs` and visit http://127.0.0.1:4173. Requires Node 20+, Python 3.10+, and FFmpeg for video preparation. No npm packages required.

Drop recordings into ~/Downloads/FC recordings and ask Astra in this checkout to “Analyze all new recordings in parallel and update Matches.” See AGENTS.md for the ingestion procedure. Refresh the Node homepage to see pending videos. Duplicate content is skipped. Only reviewed event records produce stats. Run `node export.mjs` to refresh offline pages and CSVs. Both commands accept --folder PATH.

Ratings are estimates based on a 6.0 starting score and role-specific multipliers in ratings.py. Player panels explain each contribution. Team ratings average rated starters. Touch share measures observed contacts. Momentum summarizes final-third entries, box touches and xG. The original Game 1 evidence loads from frames.js. Select the original video for local playback.

## Efficient review

Run `python3 tracker.py --prepare --jobs 3 --brief` for the new queue and recording metadata without scoring the archive. Add `--folder PATH` if needed. Use `python3 inspect_play.py "video.mov" 12.3 41.8` to cache native-cadence detail sheets under .review. Optional `--fps 10` spans about two seconds and `--crop 800:500:600:200` selects a region after rotation.

After evidence generation, `node export.mjs` checks frame references, JPEG markers, goal metadata counts, touch totals and rating ranges before writing HTML. It prints a summary per match. Missing optional evidence is flagged for review. Visual attribution, play intent and actual image content still require review.

## Shared player portraits

Use players/registry.json for stable identities across teams and matches. Resolve aliases locally first. Pin ambiguous names with match.json playerIds by roster code. Verify new identities against FIFA Index, including nationality and position. Store the profile source and a direct https://images.fifaindex.com/<edition>/players/<number>.webp URL once per player. Omit photo when uncertain. Keep match roles and stats independent of the registry.

Link only. Never download, crop or cache portrait files in the project. Live and exported reports load remote images on demand, try PNG if WebP fails, and display the position when unavailable. Browser caching is automatic. Preserve original match evidence separately. Re-export after changing the registry.
