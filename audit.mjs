import {readFileSync} from 'node:fs'
import {join} from 'node:path'

export function audit(id, game, folder = join('matches', id)) {
  const {meta, players, events, stats, ratings} = game
  const check = (ok, message) => {
    if (!ok) throw new Error(id + ' · ' + message)
  }
  const goals = events.filter(e => e.outcome === 'goal')
  for (const field of ['goalCards','goalMinutes']) {
    if (meta[field]) check(meta[field].length === goals.length, field + ' count disagrees with goals')
  }
  const warnings = [...(game.portraitWarnings || [])]
  const required = new Set([...Object.values(meta.stills || {}), ...(meta.goalCards || [])])
  const counts = Object.fromEntries(Object.keys(players).map(i => [i, [0, 0]]))
  for (const e of events) {
    counts[e.id][0] += e.touches
    counts[e.id][1] += e.box
    for (const offset of e.outcome ? [-3,0,3,5,8] : [-3,0,3]) {
      if (e.frame + offset >= 0) required.add(e.frame + offset)
    }
  }
  for (const [i, [total, box]] of Object.entries(counts)) {
    check(stats[i].Touches === total && stats[i]['Touches in opposition box'] === box, 'touch totals for ' + i)
    const rating = ratings[i]?.score
    if (rating != null) check(rating >= 1 && rating <= 10, 'rating for ' + i)
  }
  if (meta.frames) {
    const raw = readFileSync(join(folder, 'frames.js'), 'utf8').trim()
    const prefix = 'window.loadFrames(' + JSON.stringify(id) + ','
    check(raw.startsWith(prefix) && /\);?$/.test(raw), 'invalid preview wrapper or slug')
    const frames = JSON.parse(raw.slice(prefix.length).replace(/\);?$/, ''))
    for (const index of required) {
      const jpg = Buffer.from(frames[index] || '', 'base64')
      check(jpg.length > 4 && jpg.readUInt16BE(0) === 0xffd8 && jpg.readUInt16BE(jpg.length-2) === 0xffd9,
        'missing or invalid JPEG at frame ' + index)
    }
    for (const [n, name] of ['Home XI','Away XI'].entries()) {
      const index = meta.stills?.[name]
      const file = n ? 'away.jpg' : 'home.jpg'
      if (index == null) warnings.push('missing ' + name)
      if (meta.portraits && index != null) {
        const jpg = readFileSync(join(folder, file))
        check(jpg.length > 4 && jpg.readUInt16BE(0) === 0xffd8, 'invalid ' + file)
      }
    }
  } else {
    check(!meta.goalCards?.length && !Object.keys(meta.stills || {}).length, 'stills require frames')
    warnings.push('no previews')
  }
  return {id, score:meta.score, players:Object.keys(players).length, events:events.length,
    previews:meta.frames ? required.size : 0, review:events.filter(e=>e.review).map(e=>e.video), warnings}
}
