# Miso in the sunset studio

Prepare a frozen GLB for a local Unity glTFast still. The project supplies
the Grab3D Maine Coon (CC0), its original 1280 × 1280 coat atlas, fitted Moon
accessory, ten whiskers and studio horizon. The honey irises approximate the
open-eye shader from the app on separate geometry. Contact shadows, the six
firefly sprites and the backdrop are part of the scene. The original rig,
texture and app files stay unchanged.

Use Node 24, Python Playwright with Chromium and a local checkout containing
the models. Run from the project root in a fresh temporary directory.

```sh
set -eu
root="$PWD"
tools="$root/tools/runway/unity-still/miso"
workdir=$(mktemp -d)
cp "$tools"/*.mjs "$workdir/"
cd "$workdir"
npm install --no-audit --no-fund @gltf-transform/core@4.5.1 @gltf-transform/functions@4.5.1 sharp@0.35.6
python "$tools/pose.py" "$root"
node miso.mjs "$root"
```

Set `CHROMIUM` to use a standalone Chromium executable. The script reads
the local app on loopback. Use `GEAR=lantern`, `GEAR=aurora` or `GEAR=''`
when invoking pose.py to try the other accessories or remove the collar.
Rebuild Miso.glb after each pose. Paw shadows match the default idle frame
at 0.32 seconds.

Open Miso.glb in the local Unity 6 glTFast WebGL demo. Use 39 inward wheel
steps from the default camera, inspect a 16∶9 preview and capture the native
3840 × 2160 canvas. Check that the player honors glTF BLEND on the shadows,
glows and irises. The framing triangle has zero area. This is a static scene
for visual review. Test live motion separately in Orysa.
