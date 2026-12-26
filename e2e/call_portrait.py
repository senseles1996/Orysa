"""Check speech deformation of both shipped GLBs without capturing any audio."""
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        page = browser.new_page(viewport={"width": 320, "height": 568})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("https://orysa.test/", lambda route: route.fulfill(content_type="text/html", body="""
            <div class="call-stage"><canvas style="width:288px;height:216px"></canvas></div>
            <script src="/static/avatar3d.js"></script>"""))
        page.route("**/static/avatar3d.js", lambda r: r.fulfill(path=ROOT / "static/avatar3d.js"))
        page.route("**/models/*.glb", lambda r: r.fulfill(
            path=ROOT / "static/models" / Path(r.request.url).name, content_type="model/gltf-binary"))
        for body, lower, upper in (("female", 1520, 1539), ("male", 596, 404)):
            page.goto("https://orysa.test/")
            page.evaluate("""async body => {
              window.viewer = await OrysaAvatar3D.mountAvatar3D(document.querySelector('canvas'), {body});
              viewer.setZoom(3);
              window.meshes = viewer.group.getObjectsByProperty('isSkinnedMesh', true)
                .filter(m => m.morphTargetDictionary?.jawOpen !== undefined);
              window.skin = meshes.find(m => m.material.name === 'Skin');
              window.opening = () => skin.morphTargetInfluences[skin.morphTargetDictionary.jawOpen];
            }""", body)
            assert page.evaluate("""([lower, upper]) => {
              const delta = skin.geometry.morphAttributes.position[skin.morphTargetDictionary.jawOpen];
              return meshes.length === 3 && opening() === 0 &&
                delta.getY(lower) < -.008 && Math.abs(delta.getY(upper)) < .0001 &&
                meshes.every(m => m.geometry.morphAttributes.position.at(-1).array.every(Number.isFinite));
            }""", [lower, upper])
            page.evaluate("""window.speech = setInterval(() =>
                dispatchEvent(new CustomEvent('orysa:speaking', {detail:1})), 30)""")
            page.wait_for_function("opening() > .75")
            assert page.evaluate("""meshes.every(m => m.morphTargetInfluences[
                m.morphTargetDictionary.jawOpen] === opening())""")
            page.evaluate("clearInterval(speech)")
            page.wait_for_function("opening() === 0")
            page.evaluate("viewer.stop()")
        page.emulate_media(reduced_motion="reduce")
        page.goto("https://orysa.test/")
        assert page.evaluate("""async () => {
            const viewer = await OrysaAvatar3D.mountAvatar3D(document.querySelector('canvas'));
            const body = viewer.group.getObjectByName('Body');
            const reduced = body.morphTargetDictionary.jawOpen === undefined;
            viewer.stop();
            return reduced;
        }""")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check()
