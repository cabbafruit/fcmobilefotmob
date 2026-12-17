import re
import argparse, csv, hashlib, json, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from scoring import score
from portraits import Registry
from ratings import PROFILES, POSITIONS, CATEGORIES

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--prepare', action='store_true')
parser.add_argument('--folder', type=Path, default=Path.home()/'Downloads'/'FC recordings')
parser.add_argument('--jobs', type=int, default=3)
parser.add_argument('--brief', action='store_true', help='Prepare only and print a compact queue')
args = parser.parse_args()
if args.brief and not args.prepare:
    parser.error('--brief requires --prepare')

def write_csv(path, rows):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w',encoding='utf-8-sig',newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp = Path(out.name)
    if path.exists() and path.read_bytes() == tmp.read_bytes():
        tmp.unlink()
    else:
        tmp.replace(path)

registry = Registry()
games = {}
seen = set()
for path in sorted(root.glob('matches/*/match.json')):
    meta = json.loads(path.read_text())
    if not re.fullmatch('[a-z0-9-]+',path.parent.name) or not re.fullmatch('[a-f0-9]{64}',meta['sha256']):
        raise ValueError('Invalid match slug or digest')
    if meta.get('frames') and not path.with_name('frames.js').exists():
        raise ValueError('Missing frame data')
    if meta['sha256'] in seen:
        raise ValueError('Duplicate recording '+str(path))
    folder = path.parent
    if not args.brief:
        games[folder.name] = score(folder, meta, lambda file,rows:write_csv(folder/file,rows))
        registry.resolve(games[folder.name])
    seen.add(meta['sha256'])

def fingerprint(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):
            digest.update(block)
    return digest.hexdigest(),path

def prepare(item):
    digest,path = item
    dest = root/'.review'/digest
    dest.mkdir(parents=True,exist_ok=True)
    manifest = dest/'source.json'
    info = json.loads(manifest.read_text()) if manifest.exists() else {}
    if (not info.get('parts') or info.get('video') != path.name
            or any(not Path(p['path']).is_file() or Path(p['path']).stat().st_size != p['bytes']
                   for p in info['parts'])):
        data = json.loads(subprocess.check_output([
            'swift', '-suppress-warnings', '-module-cache-path',
            str(root/'.review'/'swift-cache'), str(root/'native_video.swift'),
            str(path.resolve()), str(dest)]))
        data['recorded'] = data.get('recorded') or info.get('recorded')
        info = dict(video=path.name, sha256=digest, **data)
        manifest.write_text(json.dumps(info, indent=2)+'\n')
    if args.brief:
        return json.dumps(dict(directory=str(dest), **info))
    return str(dest)

videos = sorted(p for p in args.folder.glob('*') if p.is_file() and p.suffix.lower() in {'.mp4','.mov','.mkv','.webm','.m4v'})
with ThreadPoolExecutor(max_workers=args.jobs) as pool:
    pending = {key:path for key,path in pool.map(fingerprint,videos) if key not in seen}
    if args.prepare:
        for result in pool.map(prepare,pending.items()):
            print(result)
if args.brief:
    print(json.dumps(dict(new=len(pending), skipped=len(videos)-len(pending), folder=str(args.folder))))
    raise SystemExit
print(json.dumps(dict(games=games,pending=[p.name for p in pending.values()],profiles=PROFILES,positions=POSITIONS,categories=CATEGORIES)))
