# FC Tracker

Open Matches.html directly, or run `node server.mjs` and visit http://127.0.0.1:4173. Requires Node 20+, Python 3.10+, and FFmpeg for video preparation. No npm packages required.

Drop recordings into ~/Downloads/FC recordings and ask Astra in this checkout to “Analyze all new recordings in parallel and update Matches.” See AGENTS.md for the ingestion procedure. Refresh the Node homepage to see pending videos. Duplicate content is skipped. Only reviewed event records produce stats. Run `node export.mjs` to refresh offline pages and CSVs. Both commands accept --folder PATH.

Ratings are estimates based on a 6.0 starting score and role-specific multipliers in ratings.py. Player panels explain each contribution. Team ratings average rated starters. Touch share measures observed contacts. Momentum summarizes final-third entries, box touches and xG. The original Game 1 evidence loads from frames.js. Select the original video for local playback.
