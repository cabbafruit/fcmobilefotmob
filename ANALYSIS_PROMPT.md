# FC Tracker master analysis prompt

Analyze every new FC Mobile recording in parallel and update the local tracker website. Follow AGENTS.md in this checkout. If I specify games or a folder, limit the run to that scope. Skip duplicates and previously reviewed games unless explicitly asked to revisit them. Work through preparation, observation, validation and export. Do not commit or push unless requested.

## 1. Establish the match

Use Astra’s native video analyzer (get_metadata then video_view) for every review, including close calls. Never use FFmpeg, ffprobe, contact sheets, inspect_play.py or exported previews for analysis. If native review fails, report the blocker without switching analyzers.

Run `python3 tracker.py --prepare --jobs 3 --brief` in this checkout. Use --folder PATH to override ~/Downloads/FC recordings. Read parts from .review/<digest>/source.json. Files over 512 MiB are automatically split with Apple AVFoundation without re-encoding. For split recordings, launch one independent subagent per part in parallel, batching only when slots are full. Give each worker its path, start, end and these review rules. Workers use native video_view, reuse the source reference and return observed events, clock, lineup and uncertainty with original video seconds (part.start + local seconds). Never write shared match files from workers. The coordinator checks both sides of boundaries for possession, assists, substitutions and duplicates, then merges once using the original SHA-256, filename and recording time. Never commit clips, originals or .review.
- Watch the entire live sequence from kickoff to whistle, including quiet possession, restarts and added time. Request dense native video_view windows for close decisions. Six-fps website previews can skip contact. Check for cuts, duplicated sequences, pauses and missing play. Replays and highlights are alternate views of the same event.
- Use original recording metadata, full SHA-256 and a unique lowercase slug. Verify scoreboard order, kits, attacking direction each half, kickoff, halftime and final score from footage. Distinguish video seconds from game clock. Never infer facts from filenames.
- Build both starting XIs from visible evidence. Cross-check lineup, shirt number, nameplate, position and movement across frames. A selection cursor can switch before reception. Track same-name players by team and code. Use one unique case-sensitive alphanumeric character per player and roles from ratings.py. Order formation lines from keeper forward, left to right from that team's perspective.
- Track active players. Record each substitution once on the outgoing player with `sub:X` for incoming X, zero contacts and matching end/start minutes. Verify changes at halftime too. Exclude unused bench players. Never fill a missing identity from a typical squad.

## 2. Decide who touched the ball

For every shot, possible assist, contested touch, turnover and save, reconstruct the sequence from the last confirmed possession through the next controlled touch, restart or whistle.

1. Follow the ball for several frames before contact. Use pitch markings to compensate for camera pan and zoom. Estimate its direction, speed, height, spin and likely continuation.
2. Step through the overlap. Check whether foot, head, torso or glove could reach the ball in three dimensions at that instant. Look for synchronized contact, separation, a new impulse, changed rotation or control. A shadow helps distinguish a high ball from one on the ground.
3. Follow the exit path. Compare with the expected uninterrupted flight. Allow for gravity, curl, turf bounce, camera changes and game animation. A sharp change supports contact but does not identify the player by itself. A slight glance can preserve direction. Check speed and height too.
4. Test the competing explanation. Could the same path occur without that player touching it? A nearby avatar, diving animation, cursor change, crowd reaction or two silhouettes overlapping is insufficient. Check another angle if available. Do not award an extra action without positive evidence.

**Example only.** Yamal strikes toward goal. Messi dives nearby. The ball continues along the expected arc and speed into the keeper's gloves with no evidence of a second contact. Record Yamal's saved shot and the keeper's save. Give Messi no touch or header, and Yamal no pass, chance created or xA for that strike. Measure the shot from Yamal's strike point. If another play shows a confirmed deliberate header from a delivery, credit that header and evaluate the delivery separately. An accidental brush alone establishes neither a pass nor a deliberate shot.

## 3. Log possession and distribution

- **Touches** count discrete player-ball contacts, including control, dribble taps, releases, shots and defensive contacts. A first-time shot or pass is one contact. A trap then kick is two. Never count frames of sustained contact, strides without contact or the same touch twice across rows. Group uninterrupted touches only when timing and attribution remain clear.
- **Box touches** are the subset where the ball is on or inside the opposing penalty-area boundary at contact. Use field coordinates, not the player's feet or where the ball lands. A flight through the area adds nothing.
- **Pass** means an intentional delivery to a teammate or space for a teammate, including corners, free-kick deliveries, crosses, cutbacks, through balls, deliberate layoffs and keeper distribution. Use `pX` only after intended teammate X controls or deliberately plays it, including first-time actions. Use `miss` for a failed delivery, interception or ball out. A ricochet, shot rebound or aimless clearance is not a completed pass. A whistle before reception uses `release`. A throw-in uses `throw:X` for a verified recipient, without a duplicate pass.
- **Modifiers** follow the pass. Use `third` when the ball goes from outside into the attacking third, not for circulation within it. Use `line` when the pass bypasses an identifiable defensive or midfield line of at least two opponents to a teammate beyond it. A forward pass alone is insufficient. For consistency use `long` for deliveries covering an estimated 25 m or more along the pitch, ground or aerial, including unsuccessful attempts. Estimate from field markings. This distance is a review convention. The scorer counts line breaks and third entries only on completions.
- **Carry** (`carry`) means moving with control without necessarily engaging anyone. Running into space, cutting back unopposed, skill animations and outrunning a trailing player alone earn no take-on.
- **Successful dribble** (`beat:X`) requires a specific opponent actively challenging or closing the route, a move past that opponent and retained usable control shown by the next touch or deliberate action. A defender who stays goal-side has not been beaten. Count distinct opponents only when each challenge is clear. One move against one defender is one duel even with several feints.
- **Failed dribble** (`fail:X`) means X knocks the ball away during an attempted take-on. **Dispossessed without a take-on** (`lost:X`) means X strips a player controlling or shielding it. Choose one. At identical video time add X's `tackle:Y` against carrier Y. Never turn an unforced heavy touch, failed pass or ball rolling out into a tackle. Describe unsupported losses in notes.

## 4. Classify attempts and creation

A **shot** is a deliberate attempt to score, including a header, volley, toe poke, direct free kick, penalty or intentional rebound finish. Judge intent at release using body orientation, strike motion, target, available teammates and projected flight. A blocked effort can be a shot even if it travels centimetres. A cross caught by the keeper, a miscontrol or a ball simply passing near goal is insufficient. Inspect ambiguous cross-shots from before release. Count one outcome per attempt.

| Tag | Decision |
|---|---|
| goal | Awarded goal confirmed by score and restart or final result. A keeper touch on the way in earns no save. |
| saved | Keeper stops a goal-bound effort by catching, parrying or tipping it away, including onto the frame. Add a separate keeper save at contact. |
| blocked | Outfield defender stops or materially diverts the attempt away. Add the verified defender's block. Do not add a keeper save for collecting a dead ball. |
| wood | Effort hits post or bar and stays out without a decisive save. Frame then in is a goal. |
| wide | Effort misses high or wide without a decisive intervention. |

A loose rebound requires a new deliberate attempt for a second shot. A double parry of one effort is one save. Do not count disallowed goals, dead-ball follow-ups, replays or shootout kicks as live match attempts. Flag own goals and other outcomes the schema cannot represent faithfully.

**Shot fields** use `outcome:depth:offset:body:pressure:placement:pace`. Measure at the final deliberate strike, never the save or landing point.

- Depth is perpendicular distance to goal line in metres, positive. Offset is absolute lateral distance from goal centre in metres. Use goal width 7.32 m, six-yard line 5.5 m, penalty spot 11 m and box line 16.5 m as perspective references. Do not enter diagonal range as depth.
- Body is `head`, `foot` or `pen`. Pressure is 1 for a credible immediate challenge restricting the strike at contact, otherwise 0. A distant defender or keeper merely standing in goal is insufficient.
- Estimate placement from 0 for central to 1 for an extreme corner using projected goal-plane location. Pace is 1 for a clearly driven fast effort, 0 for ordinary or soft pace. Compare travel over video time with distance, accounting for slow motion. These are estimation conventions. Never infer quality from whether it scored. For off-target or blocked efforts placement and pace do not affect xGOT. Note uncertain inputs.

**Let scoring.py calculate the metrics.**

- xG uses depth, offset, body and pressure. Penalties receive 0.76. Non-penalty xG excludes them. xGOT adds placement and pace only for goals and saves. On target = goals + saved. Off target = wide + wood. Blocked attempts count in total shots and the accuracy denominator.
- A **big chance** is a shot with unrounded model xG at least 0.30. Every such non-goal is a big chance missed, including saves and blocks. Check close central finishes, open goals and one-on-ones carefully, but never adjust inputs to reach a threshold. An opportunity without a shot does not generate shot xG or a big chance missed here.
- A **chance created** comes from a verified completed pass to the eventual non-penalty shooter. The scorer links the recipient's shot within four video seconds of the pass, including exactly four, while only that recipient acts and no substitution intervenes. The passer earns the shot's xG as xA and an assist if it scores. An assisted goal also counts as a chance created. No extra tags.
- Check every generated creator against the film. A pre-assist, dummy, nearby run, shot parried to a teammate or penalty won earns no automatic creation credit. A self-created shot needs no passer. Preserve true timestamps and intervening actions. Flag any mismatch between the automatic rule and the observed play.

## 5. Defending, duels and restarts

- `int` cuts out an intended opposition pass. `rec` secures a genuinely loose ball without directly tackling or cutting a pass. `clear` deliberately removes immediate danger without a clear passing target. `block` stops a shot. Choose the action supported by the ball's origin. Do not stack recovery on every interception, tackle or save. A subsequent distinct pass or clearance can be logged.
- `tackle:X` knocks the ball away from carrier X, even if a teammate collects it. A missed lunge, mere pressure or interception is insufficient. Verify the matching loss. Defensive contributions sum tackles, blocks, clearances and interceptions.
- `win:X` is a ground contest won against X for a disputed ball when no more specific duel tag accounts for it. `air:X` is a contested aerial ball won against X by clearly winning the challenge. An uncontested header is no duel. Record only the winner's duel tag. A contested headed shot can also earn an aerial win.
- `foulby:X` goes on the fouled player when X commits a confirmed foul. Check whistle, advantage indication and restart direction. `beat`, `tackle` and `foulby` already award ground wins. Never duplicate with `win`. Record `off` on the penalized attacker only after confirmed offside. Position alone is insufficient.
- `save` belongs only to the keeper stopping a qualifying shot. Distinguish crosses claimed, sweeper actions, routine back-passes and loose-ball pickups. Track subsequent distribution separately. Verify corners, goal kicks, throw-ins, free kicks and penalties against restart location and possession. Use notes for cards, injuries or unsupported details. Do not invent tags.

## 6. Record, audit and publish locally

Prepare match.json, roster.csv and events.txt in each review directory using matches/game-1 for structure. Follow AGENTS.md for optional assets. Each chronological event row uses:

```text
video_seconds MM:SS playerCode contacts.boxContacts tags Optional note
```

Use the visible clock including added time such as `90:00+2`. The dot separates integer counts, so `4.2` means four contacts including two in the box. Use actual action times. Keep a pass at release and a save at keeper contact. Start notes with uppercase or a standalone `~` followed by the uncertainty. A flagged row still scores. If evidence is insufficient for a stat, omit the disputed tag. Use `review` with zero contacts only for an identified actor with no countable action. If identity itself is unknown, keep a timestamped review note outside scored rows. Never fabricate a player or contact to pass validation.

Before merging, independently retrace every shot backwards from outcome to strike to potential creator. Check all contested touches, duels, substitutions and goals against footage. Verify halftime and full-time totals, active players, minutes, direction changes, box counts and duplicate events. Hold incomplete matches for review if required facts are missing.

Move completed records to matches/<unique-lowercase-slug>. Run `node export.mjs` once after all workers finish. Resolve errors from footage and rerun if necessary. Inspect Matches.html and exported records. Check both teams' scores, rosters, ratings, event totals, shot outcomes, opposing saves, assists, xA, big chances missed, pass and dribble ratios and balanced duels. Investigate rating outliers through their events. Never tune events to a desired rating.

Report games processed, duplicates skipped, scores, website update status and unresolved decisions with video timestamps, competing interpretations and affected stats. Distinguish estimated inputs from confirmed observations.


## 7. Website and export checklist

Verify match title, video filename, recorded timestamp, sha256, minutes, score, half and both sides against source evidence. Check these CSV columns after export. Use the source records for corrections. Never hand-fill calculated columns.

**players.csv (52 shared fields, 61 total for new matches)**

- id, team, player, role, start, end
- Minutes played, Goals, Assists, Expected goals (xG), Expected goals on target (xGOT), Expected assists (xA)
- xG + xA, Completed passes, Pass attempts, Accurate passes %, Chances created, Shots on target
- Shots off target, Shots, Shot accuracy %, Big chances missed, Touches, Touches in opposition box
- Dribbles won, Dribble attempts, Successful dribbles %, Passes into final third, Line-breaking passes, Long balls completed
- Long balls attempted, Accurate long balls %, Dispossessed, Offsides, Non-penalty xG, Defensive contributions
- Tackles, Blocks, Clearances, Interceptions, Recoveries, Dribbled past
- Saves, Ground wins, Ground duels, Ground duels won %, Aerial wins, Aerial duels
- Aerial duels won %, Was fouled, Fouls committed, Rating

For new matches append Goals conceded, xGOT faced, Goals prevented, Diving save, Saves inside box, Acted as sweeper, Punches, Throws and High claim after Rating. Leave these nine fields blank for outfield players. Games 1 and 2 retain 52 fields.

**events.csv (24 fields)**

- frame, video, clock, id, team, player
- action, related, touches, box, review, note
- outcome, creator, xG, xGOT, depth_m, offset_m
- distance_m, angle_deg, body, pressure, placement, pace

Check that beat credits the opponent with Dribbled past, and that foulby charges the offender. Verify percentages against attempts or resolved duels. Zero attempts give a blank rate. Check xG + xA before rounding. Event frame and video derive from six-fps indexing, distance and angle from shot coordinates, and related IDs from tags. Check blank conditional fields on non-shots. Verify website touch share from contact totals, attacking momentum against timed final-third entries, box touches and xG, and team ratings against rated starters.

## 8. Goalkeepers in new matches

For every new recording, including fast reviews, use GK/G or SK/SWK for each goalkeeper. Keep Games 1 and 2 on their original CSV schema. Show the same keeper panel using saved events, with dashes for the five untracked action types. Use the same reviewed events for the live and offline reports. Do not copy sample numbers. Use the versioned keeper formula below.

Show only these 16 metrics in the keeper's Top stats panel, in this order.

1. Minutes played
2. Saves
3. Goals conceded
4. xGOT faced
5. Goals prevented
6. Accurate passes
7. Accurate long balls
8. Diving save
9. Saves inside box
10. Acted as sweeper
11. Punches
12. Throws
13. High claim
14. Recoveries
15. Clearances
16. Touches

Track the keeper on the pitch in event order, including same-minute substitutions. Log each opponent goal and saved attempt once on the shooter. Log a separate save on the active keeper for each saved shot before another attempt or substitution. The scorer sums unrounded opposing on-target xGOT while active and subtracts goals conceded for goals prevented. Negative values are valid. Saves inside box use the strike location (depth ≤ 16.5 m and absolute offset ≤ 20.16 m), regardless of keeper position. Show both expected metrics to two decimals and passing as completions/attempts (rounded percent), with a dash for zero attempts.

Use these tags on the keeper's existing contact row. Count each action once. Modifiers add no contacts. Place tags before notes.

- `save dive` for a confirmed diving stop. A dive without a save earns neither tag.
- `sweep` for coming outside the area to cut out danger. Add `int`, `rec` or `clear` only when independently supported. Routine distribution is excluded.
- `punch` for deliberately knocking an aerial ball away with a fist. Exclude ordinary parries.
- `gkthrow pX`, `gkthrow miss` or `gkthrow release` for hand distribution, including rolls. Apply `long` at 25 m. Keep `throw:X` exclusively for touchline throw-ins.
- `claim` for securely catching a high cross or aerial delivery. Exclude routine collections and caught shots. Never combine with punch for the same contact.

Flag ambiguous actions and omit disputed tags. Reconcile keeper totals with opposing on-target shots, goals and xGOT before rounding. Verify every save and keeper change. Confirm both reports use the keeper panel and outfield players retain their usual sections.

## 9. Player ratings

Use the current model in ratings.py for every match. Start at 6.0, apply position-weighted contributions, and clamp to 1–10. Rank players on observed actions without extrapolating substitutes to a full match. The weights are project estimates.

- Finishing uses open-play and non-penalty set-piece goals, non-penalty xG and shot execution (xGOT minus xG on non-penalty shots on target). Penalties use a smaller actual-versus-expected result. Big chances missed remain visible and their expected cost already enters through xG.
- Creation uses assists, xA and chances created. Passing values short and long attempts separately, with premiums for completed line breaks and final-third entries. Carries use dribbles won and dispossessions. Add capped box involvement on non-shot rows and a small offside deduction.
- Use standalone ground duels in the duel component. Tackles, dribbles and fouls contribute through their own actions. Aerial duels contribute separately. Weight defending actions by role and award eligible defensive roles a clean-sheet bonus after 60 game-clock minutes.
- Rate all keepers on goals prevented (unrounded xGOT faced minus goals conceded), saves, distribution, common defensive actions and qualifying clean sheets. Add difficulty and specialist actions where the detailed keeper evidence is tracked. Throws are covered by distribution when the pass outcome is recorded. A conceded goal suffices for keeper eligibility.
- Total touches measure involvement. Combined xG + xA, defensive contributions, accuracy percentages and raw shot counts are display metrics derived from actions already represented in the model. Games 1 and 2 keep their original CSV columns and omit untracked keeper details from the breakdown.

## Automated review steps

Verify source.json against the original. Investigate missing timestamps. Never use modification time. Use sparse native windows for navigation and dense native windows around contacts.

Use the audit summary from node export.mjs for programmatic checks. Investigate errors, warnings and flagged seconds. Avoid dumping historical match JSON or rechecking arithmetic by hand. Still verify identities, actions, scoring decisions, shared player identities and visual evidence against footage.

## Shared player portraits

Use players/registry.json for stable identities across teams and matches. Resolve aliases locally first. Pin ambiguous names with match.json playerIds by roster code. Verify new identities against FIFA Index, including nationality and position. Store the profile source and a direct https://images.fifaindex.com/<edition>/players/<number>.webp URL once per player. Omit photo when uncertain. Keep match roles and stats independent of the registry.

Link only. Never download, crop or cache portrait files in the project. Live and exported reports load remote images on demand, try PNG if WebP fails, and display the position when unavailable. Browser caching is automatic. Preserve original match evidence separately. Re-export after changing the registry.

## Key actions (reviewVersion 5)

Review both teams for these modifiers on every new recording. Set reviewVersion to 5 in match.json. Use one modifier per action before notes. Flag ambiguous evidence without awarding a bonus.

- Add `cross` to `pX` or `miss` for an intentional wide delivery into the penalty area, including wide set pieces and low deliveries. Exclude short corners, shots and square passes originating centrally. Use normal pass completion rules. Verify accurate crosses / attempts and percentage. Crosses already count in passing and receive no separate bonus.
- Add `goalline` to `block` for a shot or `clear` for a loose ball when an outfielder prevents the ball crossing the goal line at the line. Count the base action once.
- Add `lastman` to `tackle:X` only when the final covering defender denies a clear path to goal. Verify the paired loss.
- Add `penwon` to `foulby:X` only for the identified victim of a confirmed penalty award. Never infer the winner from the taker.
- Check automatic penalty saves from saved pen shots paired with save. Include dive when observed. Verify big chances created against the final pass for each non-penalty shot with unrounded xG >= 0.30, including goals.
- Check the eleven new player export columns for modern games (big chances created, accurate crosses, cross attempts, cross percentage, clearances off the line, last-man tackles, penalties won, penalty saves, progressive passes, progressive carries and penalties conceded). Games 1–2 retain original columns. Games 1–4 lack full modifier coverage unless explicitly re-reviewed.

- Verify progressive passes as completed passes with line or third, counting each delivery once. A line break takes priority for rating. Check penalties conceded against the opponent named by foulby:X on a penwon row.
- Use a separate `carry progress` row when the player moves the ball under control at least 10 metres closer to goal and ends in the attacking third. Use pitch markings to verify distance. Count once per uninterrupted run. Exclude the metres gained in a take-on, separate any subsequent action and never reuse touches. If uncertain use ordinary carry and flag the decision. Older reviews through version 4 lack this coverage.
