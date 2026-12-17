"""Probe an optional detector with Orysa's synthetic WebGL fixtures, never real photos.

Input is the output directory of e2e/face_fit.py --capture. The detector is
a separate, locally reviewed checkout of the Orysa Face Landmarker draft.
The page runs on an intercepted test origin: no app DB, network or CDN.
This checks ordering and response range, not real-world facial similarity.
"""
from argparse import ArgumentParser
import base64
import json
from pathlib import Path
from statistics import mean
from shutil import which
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ASSETS = {
    'photo3d.js', 'face-worker.js', 'face-vision-1.4.0.js', 'face-wasm-1.4.0.js',
    'face-wasm-1.4.0.wasm', 'face_landmarker.task', 'mediapipe-face.js',
}
FIELDS = ('jaw_width', 'cheek_full', 'face_width', 'face_length')


LEVELS = (850, 925, 1000, 1075, 1150)


def cross_check(report, body, field):
    """Fit three knots on one mesh, evaluate two unseen levels on the other."""
    other = 'male' if body == 'female' else 'female'

    def values(name):
        rows = [report[name + ('-neutral' if level == 1000 else f'-{field}-{level}')]
                for level in LEVELS]
        return [row.get(field) for row in rows]

    train, test = values(other), values(body)
    if None in train + test:
        return {'state': 'incomplete'}
    a, b, c = train[::2]
    if not a < b < c:
        return {'state':'non_monotone_training', 'raw':test, 'training_knots':[a,b,c]}
    samples = test[1::2]
    actual = (.925, 1.075)
    predicted = [max(.85, min(1.15, 1 + .15*(v-b)/((c-b) if v>b else (b-a))))
                 for v in samples]

    def error(xs):
        return round(mean(abs(x-y) for x, y in zip(xs, actual)), 5)

    return {'raw':test, 'training_knots':[a,b,c], 'ordered':all(x < y for x,y in zip(test,test[1:])),
            'raw_mae':error(samples), 'calibrated_mae':error(predicted),
            'predicted':[round(v,5) for v in predicted]}


def probe(frames, detector, sweep):
    static = detector / 'static'
    for name in ASSETS:
        if not (static / name).is_file():
            raise FileNotFoundError(f'Missing {name}. Use a reviewed Face Landmarker checkout.')
    unexpected = []

    def intercept(route):
        url = urlsplit(route.request.url)
        if url.scheme == 'https' and url.netloc == 'fit.test' and route.request.method == 'GET':
            if url.path == '/':
                return route.fulfill(body='<!DOCTYPE html><title>Orysa geometry</title>',
                                     content_type='text/html')
            name = url.path.removeprefix('/static/')
            if url.path.startswith('/static/') and name in ASSETS:
                mime = {'.js':'text/javascript', '.wasm':'application/wasm'}.get(
                    Path(name).suffix, 'application/octet-stream')
                return route.fulfill(path=static / name, content_type=mime)
        unexpected.append((route.request.method, url.netloc, url.path))
        return route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which('chromium'), args=['--disable-webgl'])
        context = browser.new_context(service_workers='block')
        context.route('**/*', intercept)
        page = context.new_page()
        page.goto('https://fit.test/')
        page.add_script_tag(url='https://fit.test/static/mediapipe-face.js')
        page.evaluate("""() => {
          window.probe = async src => {
            const img = new Image();
            img.src = "data:image/png;base64," + src;
            await img.decode();
            const c = document.createElement('canvas');
            c.width = c.height = 512;
            const ctx = c.getContext('2d');
            ctx.fillStyle = '#c1bfc8';
            ctx.fillRect(0,0,512,512);
            ctx.drawImage(img, (512-img.width)/2, (512-img.height)/2);
            const stop = new AbortController();
            const timer = setTimeout(() => stop.abort(), 18000);
            try {
              const result = await OrysaFaceLandmarker.detect(c,stop.signal,
                {skin_tone:['#c68642'],hair_color:['#231810']});
              return result;
            } finally {
              c.width = c.height = 0;
              clearTimeout(timer);
            }
          };
        }""")
        report = {}
        views = ['narrow', 'neutral', 'wide', 'side']
        if sweep:
            views += [f'{field}-{level}' for field in FIELDS[:2] for level in LEVELS if level != 1000]
        for body in ('male','female'):
            for view in views:
                key = body + '-' + view
                frame = (frames / (key + '.png')).read_bytes()
                response = page.evaluate('src => window.probe(src)', base64.b64encode(frame).decode())
                assert response and response['state'] in ('quality','none','single','multiple'), key
                result = report[key] = {'state':response['state']}
                if response['state'] == 'single':
                    result.update({k:round(response['estimate'][k], 5) for k in FIELDS})
        browser.close()
    assert not unexpected, unexpected
    for body in ('male','female'):
        samples = [report[body+'-'+view] for view in ('narrow','neutral','wide')]
        if any(sample['state'] != 'single' for sample in samples):
            report[body + '-ordering'] = 'unavailable'
            continue
        report[body + '-ordering'] = {k:samples[0][k] < samples[1][k] < samples[2][k]
                                      for k in ('jaw_width','cheek_full')}
    if sweep:
        report['calibration'] = {body+'-'+field:cross_check(report, body, field)
                                 for body in ('male','female') for field in FIELDS[:2]}
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--frames', type=Path, required=True)
    parser.add_argument('--detector', type=Path, required=True)
    parser.add_argument("--sweep", action="store_true", help="Test one slider at a time")
    options = parser.parse_args()
    probe(options.frames, options.detector, options.sweep)
