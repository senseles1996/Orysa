"""Sample the active studio rig at fixed times. No camera input or recording."""
from functools import partial
from http.server import ThreadingHTTPServer
import argparse
import json
import os
from pathlib import Path
from shutil import which
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'e2e'))
from metaperson_hands import LocalFiles, SETUP

# Model ID, caption key, top, trousers, shoes, hairstyle, expression, action, frame at 30 Hz.
JOBS = [
    (15, 'm1', 2, 2, 1, 2, 2, 17, 49),
    (17, 'd1', 1, 1, 2, 2, 1, 18, 203),
    (26, 'z', 0, 0, 0, 0, 1, 19, 519),
    (27, 't', 0, 0, 0, 0, 8, 18, 84),
]

PAIR = [
    (16, 's', 1, 0, 0, 1, 1, 2, 34),
    (25, 'm', 1, 0, 0, 0, 1, 2, 34),
]

SAMPLE = """async ([id, label, topStyle,bottomStyle,shoeStyle,hairStyle,emotion,motion,frame])=>{
  await player.select(document.body,id-1);
  const s={topStyle,bottomStyle,shoeStyle,hairStyle,emotion,motion};
  actor.portrait(s,null);
  actor.play(2);
  actor.tick(0,0,0,0);
  actor.play(motion);
  for(let i=0;i<frame;i++)actor.tick(1/30,0,0,0);
  actor.root.updateMatrixWorld(true);
  const nodes={},morphs={};
  actor.root.traverseVisible(n=>{
    if(n.isBone||(!n.isMesh&&n.name))
      nodes[n.name]=[n.position.toArray(),n.quaternion.toArray(),n.scale.toArray()];
    if(n.morphTargetInfluences)morphs[n.name]=n.morphTargetInfluences;
  });
  return {s,nodes,morphs,id:actor.id};
}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", action="store_true", help="Sample Solomiia and Maksym")
    jobs = PAIR if parser.parse_args().pair else JOBS
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(LocalFiles, directory=ROOT))
    with server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or which("chromium"),
                                     args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
        try:
            page = browser.new_page()
            source = (ROOT / "static/portrait-player.js").read_text().replace(
                "scene.add(actor.root);", "window.actor=actor;scene.add(actor.root);")
            page.route("**/static/portrait-player.js", lambda r: r.fulfill(
                body=source,content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.evaluate(SETUP)
            poses = {job[1]: page.evaluate(SAMPLE, job) for job in jobs}
            Path("poses.json").write_text(json.dumps(poses))
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    main()
