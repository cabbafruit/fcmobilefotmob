import re
import argparse, csv, hashlib, json, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from scoring import score
from ratings import PROFILES, POSITIONS, CATEGORIES

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--prepare', action='store_true')
parser.add_argument('--folder', type=Path, default=Path.home()/'Downloads'/'FC recordings')
parser.add_argument('--jobs', type=int, default=3)
args = parser.parse_args()

def write_csv(path, rows):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode='w',encoding='utf-8-sig',newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    Path(out.name).replace(path)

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
    games[folder.name] = score(folder, meta, lambda file,rows:write_csv(folder/file,rows))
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
    if not (dest/'ready').exists():
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-vf',
            'fps=1,scale=600:-2,tile=3x4','-q:v','3',str(dest/'sheet-%04d.jpg')], check=True)
        (dest/'ready').write_text(path.name)
    return str(dest)

videos = [p for p in args.folder.glob('*') if p.is_file() and p.suffix.lower() in {'.mp4','.mov','.mkv','.webm','.m4v'}]
with ThreadPoolExecutor(max_workers=args.jobs) as pool:
    pending = {key:path for key,path in pool.map(fingerprint,videos) if key not in seen}
    if args.prepare:
        for result in pool.map(prepare,pending.items()):
            print(result)
print(json.dumps(dict(games=games,pending=[p.name for p in pending.values()],profiles=PROFILES,positions=POSITIONS,categories=CATEGORIES)))
