"""Optional offline asset production. No API request without explicit opt-in."""
import argparse
from pathlib import Path
import os
from urllib.parse import urlparse
from urllib.request import urlopen

MODEL = 'fal-ai/trellis-2'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('look', type=int, choices=range(1, 7))
    parser.add_argument('--submit-paid-job', action='store_true')
    args = parser.parse_args()
    poster = Path(__file__).resolve().parents[2] / 'static' / f'runway-{args.look}.webp'
    output = Path(f'candidate-{args.look}.glb')
    if not poster.exists() or output.exists():
        parser.error('Missing poster or candidate file already exists')
    if not args.submit_paid_job:
        print(f'Dry run: {poster.name} -> {MODEL} -> {output}. No upload, no charges.')
        return
    if not os.getenv('FAL_KEY'):
        parser.error('FAL_KEY is required in the build environment')
    import fal_client
    result = fal_client.subscribe(MODEL, arguments={'image_url': fal_client.upload_file(str(poster))})
    url = result['model_glb']['url']
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not (parsed.hostname or '').endswith('.fal.media'):
        raise ValueError('Check the output URL in your fal dashboard')
    with urlopen(url, timeout=120) as stream:
        data = stream.read(64*1024*1024+1)
    if data[:4] != b'glTF' or len(data) > 64*1024*1024 or int.from_bytes(data[8:12],'little') != len(data):
        raise ValueError('Invalid or oversized GLB')
    with output.open('xb') as handle:
        handle.write(data)
    print('Review in Blender before using', output)


if __name__ == '__main__':
    main()
