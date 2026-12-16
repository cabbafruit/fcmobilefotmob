"""Extract cached contact sheets around video seconds, using the original frame cadence."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('seconds', nargs='+', type=float)
    parser.add_argument('--crop', help='width:height:x:y after rotation')
    parser.add_argument('--fps', type=int, help='sample a wider time range, e.g. 10')
    args = parser.parse_args()
    if args.crop and not re.fullmatch(r'\d+:\d+:\d+:\d+', args.crop):
        parser.error('use --crop width:height:x:y')
    if args.fps is not None and args.fps < 1:
        parser.error('fps must be positive')
    digest = hashlib.sha256()
    with args.video.open('rb') as video:
        for block in iter(lambda: video.read(1048576), b''):
            digest.update(block)
    dest = Path(__file__).resolve().parent / '.review' / digest.hexdigest() / 'detail'
    dest.mkdir(parents=True, exist_ok=True)
    probe = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=avg_frame_rate:format=duration','-of','json',str(args.video)]))
    num, den = map(int, probe['streams'][0]['avg_frame_rate'].split('/'))
    rate = args.fps or num / den
    filters = []
    if args.fps:
        filters.append(f'fps={rate}')
    if args.crop:
        filters.append('crop=' + args.crop)
    filters.extend(['scale=340:-2','tile=4x5'])
    for t in args.seconds:
        if not 0 <= t < float(probe['format']['duration']) or not math.isfinite(t):
            parser.error(f'outside recording: {t}')
        start = max(0, t - 10 / rate)
        name = f"{t:.6f}-{args.fps or 'native'}-{(args.crop or 'full').replace(':','-')}.jpg"
        target = dest / name
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                output = Path(tmp) / name
                subprocess.run(['ffmpeg','-v','error','-ss',f'{start:.8f}','-i',str(args.video),
                                '-vf',','.join(filters),'-frames:v','1','-q:v','2',str(output)],check=True)
                output.replace(target)
        print(f'{t:g}s (start {start:.3f}s) {target}')


if __name__ == '__main__':
    main()
