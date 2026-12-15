"""Run with python e2e/wardrobe.py using Playwright and local Chromium.
Only bundled meshes are served. No app server or database is needed.
"""
from base64 import b64decode
from pathlib import Path
from shutil import which
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def serve(route):
    path = urlsplit(route.request.url).path
    if path == "/":
        return route.fulfill(body="<canvas></canvas>", content_type="text/html")
    if path.startswith("/static/models/") and path.endswith(".glb"):
        source = ROOT / "assets-b64/static/models" / (Path(path).name + ".b64")
        return route.fulfill(body=b64decode(source.read_bytes()), content_type="model/gltf-binary")
    route.abort()


def check_wardrobe():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"),
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page()
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.route("**/*", serve)
        page.goto("https://wardrobe.test/")
        page.add_script_tag(path=ROOT / "static/avatar3d.js")
        page.add_script_tag(path=ROOT / "static/face-morphs.js")
        page.evaluate("""async () => {
          const v = await OrysaAvatar3D.mountAvatar3D(document.querySelector('canvas'),
            { poster: true, top: 'jacket', bottoms: 'cargo', shoes: 'boots' });
          const check = (ok, why) => { if (!ok) throw Error(why); };
          for (const body of ['female', 'male']) {
            const material = pattern => v.group.getObjectsByProperty('isSkinnedMesh', true)
              .find(o => pattern.test(o.material.name)).material;
            await v.setConfig({body, eye_color:'#3b2314', hair_color:'#1a1a1a'});
            const irisColor = material(/^iris$/i).color.clone();
            check(irisColor.r < 0.2 && irisColor.r > irisColor.b, 'washed out brown iris');
            const hair = material(/^hair/i);
            check(hair.sheenColor.getHexString() === '1a1a1a', 'warm cast on black hair');
            await v.setConfig({eye_color:'#3f6d8e', hair_color:'#d9b36c'});
            check(material(/^iris$/i).color.b > irisColor.b, 'blue iris');
            check(hair.sheenColor.getHexString() === 'd9b36c', 'stale hair highlight');
            await v.setConfig({eye_color:'#3b2314'});
            check(material(/^iris$/i).color.equals(irisColor), 'cumulative tint');
            for (const accessory of ['glasses','sunglasses','cap','headphones','none']) {
              const cfg = {body, accessory, face_width: body === 'male' ? 1.1 : 0.93,
                           face_length: body === 'male' ? 0.94 : 1.04};
              v.group.rotation.y += 0.45;
              await v.setConfig(cfg);
              OrysaApplyFaceShape(v, cfg);
              const items = v.group.getObjectsByProperty('name', 'headwear');
              check(items.length === Number(accessory !== 'none'), 'stale accessory');
              if (!items.length) continue;
              const [item] = items;
              check(item.parent.name === 'head', 'head attachment');
              const iris = v.group.getObjectsByProperty('isSkinnedMesh', true)
                .find(o => o.material.name === 'Iris');
              for (const yaw of [-0.28, 0.31]) {
                item.parent.rotation.y = yaw;
                v.group.updateMatrixWorld(true);
                iris.computeBoundingBox();
                const center = iris.boundingBox.getCenter(item.position.clone());
                const origin = item.getWorldPosition(item.position.clone());
                check(origin.distanceTo(iris.localToWorld(center)) < 0.004, 'eye alignment');
              }
            }
            for (const bottoms of ['cargo','trousers','shorts','skirt','jeans','cargo']) {
              await v.setConfig({ body, bottoms });
              v.renderer.render(v.scene, v.camera);
              const bags = [];
              v.group.traverseVisible(o => { if (o.name === 'cargo-pocket') bags.push(o); });
              check(bags.length === (bottoms === 'cargo' ? 2 : 0), bottoms);
              for (const bag of bags) {
                check(bag.parent.name.startsWith('thigh_'), 'missing thigh anchor');
                const before = bag.matrixWorld.clone();
                bag.parent.rotation.x += 0.2;
                bag.updateWorldMatrix(true, false);
                check(!before.equals(bag.matrixWorld), 'detached pocket');
                bag.parent.rotation.x -= 0.2;
              }
            }
            for (const top of ['tshirt','blazer','jacket','tshirt']) {
              await v.setConfig({top});
              const layers = v.group.children.filter(o => o.userData.file?.startsWith('top-'));
              check(layers.length === (top === 'tshirt' ? 1 : 2), top);
            }
          }
          v.stop();
        }""")
        browser.close()
        assert not errors, errors


if __name__ == "__main__":
    check_wardrobe()
