"""Verify the bundled skinned avatar, including shared hair, on a local renderer.

Optional --capture DIR saves actual WebGL frames from the tested neutral and
adjusted geometry. No photos, accounts, camera, or external network required.
"""
from argparse import ArgumentParser
from base64 import b64decode
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright
from wardrobe import serve

ROOT = Path(__file__).resolve().parents[1]


def check(capture, sweep):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(reduced_motion="reduce", service_workers="block")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", serve)
        page.goto("https://wardrobe.test/")
        page.add_script_tag(path=ROOT / "static/avatar3d.js")
        page.add_script_tag(path=ROOT / "static/face-morphs.js")
        result = page.evaluate("""async ({capture,sweep}) => {
          const canvas = document.querySelector("canvas");
          canvas.style.cssText = 'width:420px;height:480px';
          const v = await OrysaAvatar3D.mountAvatar3D(canvas, {
            poster:true, framing:'face', hair_style:'buzz', top:'tshirt',
            hair_color:'#37221c', eye_color:'#3b2314', top_color:'#536082'});
          const snapshots = {}, check = (ok, message) => { if (!ok) throw Error(message); };
          const mesh = re => v.group.getObjectsByProperty('isSkinnedMesh', true)
            .find(o => re.test(o.material.name));
          const xyz = o => o.geometry.attributes.position.array;
          const normals = o => o.geometry.attributes.normal.array;
          const equal = (a,b) => a.length === b.length && a.every((x,i) => x === b[i]);
          const draw = (name,angle) => {
            if (!capture) return;
            v.group.rotation.y = angle;
            // Fix the lens position before re-aiming, including the first frame.
            v.camera.position.x = 0;
            v.camera.position.z = .78;
            v.syncHeadwear();
            v.camera.updateProjectionMatrix();
            v.renderer.render(v.scene,v.camera);
            snapshots[name] = canvas.toDataURL('image/png').split(',')[1];
          };
          const first = new Map();
          for (const body of ['male','female','male']) {
            const base = {body, face_width:1, face_length:1, jaw_width:1, cheek_full:1};
            const apply = more => window.OrysaApplyFaceShape(v, {...base,...more});
            await v.setConfig(base);
            apply({});
            const skin = mesh(/^Skin$/i), hair = mesh(/^Hair/i), iris = mesh(/^iris$/i);
            const initial = xyz(skin).slice(), normal = normals(skin).slice();
            const eyes = xyz(iris).slice(), scalp = xyz(hair).slice();
            if (capture && !first.has(body + .85)) {
              draw(body + '-neutral', 0);
              if (sweep) {
                for (const field of ['jaw_width','cheek_full']) {
                  for (const level of [850,925,1075,1150]) {
                    apply({[field]:level/1000});
                    draw(body + '-' + field + '-' + level, 0);
                  }
                }
                apply({});
              }
            }
            for (const value of [.85,1.15]) {
              apply({jaw_width:value,cheek_full:value});
              check(equal(eyes,xyz(iris)), 'Eye shifted when changing cheeks or jaw');
              const face = xyz(skin).slice();
              check(!equal(face,initial), 'No skin movement');
              for(let i=0;i<face.length;i+=3) {
                if (Math.abs(initial[i]) >= .125) {
                  check(face[i]===initial[i] && face[i+1]===initial[i+1] && face[i+2]===initial[i+2],
                    'Jaw or cheek moved the shoulders');
                }
              }
              apply({jaw_width:value,cheek_full:value});
              check(equal(face,xyz(skin)), 'Editing introduced drift');
              if (!first.has(body + value)) {
                draw(body+(value<1?'-narrow':'-wide'),0);
                if (value>1) draw(body+'-side',.77);
              }
              apply({face_length:value,face_width:value});
              check(!equal(xyz(hair),scalp), 'Hair did not follow the head');
              const key = body + value;
              if (first.has(key)) check(equal(first.get(key),xyz(hair)),'Drift after changing body');
              first.set(key,xyz(hair).slice());
              apply({});
              check(equal(xyz(skin),initial) && equal(normals(skin),normal),'Reset changed skin or lighting');
              check(equal(xyz(hair),scalp),'Hair was not restored');
            }
          }
          v.stop();
          return snapshots;
        }""", {"capture":bool(capture), "sweep":sweep})
        assert not errors, errors
        if capture:
            capture.mkdir(parents=True, exist_ok=True)
            for name, data in result.items():
                (capture / (name + ".png")).write_bytes(b64decode(data))
        browser.close()


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--sweep", action="store_true", help="Also capture one-slider calibration frames")
    args = parser.parse_args()
    check(args.capture, args.sweep)
