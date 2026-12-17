"""Build FC Tracker event previews and lineup images from a reviewed recording."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile

def build(folder, video):
    path = folder / 'match.json'
    meta = json.loads(path.read_text())
    digest = hashlib.sha256()
    with video.open('rb') as source:
        for block in iter(lambda: source.read(1048576), b''):
            digest.update(block)
    if digest.hexdigest() != meta['sha256']:
        raise ValueError('Recording does not match match.json')
    stills = meta.get('stills', {})
    indices = set(stills.values()) | set(meta.get('goalCards', []))
    for line in (folder / 'events.txt').read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        frame = round(float(line.split()[0]) * 6)
        offsets = [-3, 0, 3]
        if any(tag.split(':')[0] in ('goal','saved','wide','blocked','wood') for tag in line.split()[4:]):
            offsets.extend([5, 8])
        indices.update(frame + delta for delta in offsets if frame + delta >= 0)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp)
        cache = Path(__file__).resolve().parent / '.review' / meta['sha256'] / 'native-frames'
        previous = {}
        prefix = f'window.loadFrames({json.dumps(folder.name)},'
        if meta.get('frames') and (folder/'frames.js').exists():
            raw = (folder/'frames.js').read_text().strip()
            if raw.startswith(prefix) and raw.endswith(');'):
                previous = json.loads(raw[len(prefix):-2])
        frames = {}
        missing = []
        for index in sorted(indices):
            image = cache / f'{index}.jpg'
            if image.is_file():
                data = image.read_bytes()
                if not (data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9')):
                    raise ValueError(f'Invalid JPEG: {image}')
                frames[index] = base64.b64encode(data).decode()
            elif str(index) in previous:
                frames[index] = previous[str(index)]
            else:
                missing.append(index)
        if missing:
            raise ValueError(f'Supply native JPEG frames under {cache}: {missing}')
        for side in ('Home', 'Away'):
            key = side + ' XI'
            if key in stills and meta.get('portraits'):
                (stage / (side.lower()+'.jpg')).write_bytes(base64.b64decode(frames[stills[key]]))
        payload = json.dumps(frames,separators=(',',':'))
        (stage / 'frames.js').write_text(f'window.loadFrames({json.dumps(folder.name)},{payload});\n')
        meta['frames'] = True
        (stage / path.name).write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
        for name in ('home.jpg','away.jpg','frames.js','match.json'):
            if (stage / name).exists():
                (stage / name).replace(folder / name)
        print(folder.name, len(frames), 'previews')

if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
