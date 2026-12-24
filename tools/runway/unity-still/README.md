# Unity still capture

The Orysa browser studio runs the skin, motion and expression logic. This tool freezes
two or four poses on the actual rigs, filters the skinned garments and hair, applies bone
transforms and morph weights to positions and normals, and writes one static glTF
scene for local review. No camera images, user scans, FBXs or motion clips enter the
output. This is a pose check. Test animation in the live studio separately.

Run from the project root with the local GLBs available, Python Playwright, Chromium,
Node 24 and the same glTF Transform versions used by the wardrobe generators.

```sh
set -eu
root="$PWD"
export ORYSA_MODELS="$root/static/models"
workdir=$(mktemp -d)
cp tools/runway/unity-still/{lineup.json,pair.json,stage.mjs} "$workdir/"
cd "$workdir"
python "$root/tools/runway/unity-still/measure.py"
npm install --no-audit --no-fund @gltf-transform/core@4.5.1 @gltf-transform/functions@4.5.1 @gltf-transform/extensions@4.5.1 sharp@0.35.6
node stage.mjs
```

Use the local Unity glTFast WebGL player with studio.glb. The lineup and rotation
compensate for the initial camera of the glTFast demo. Frame all four actors before
capturing the 3840 × 2160 canvas. Use the original texture sizes. The PROOF environment
variable limits the longest texture dimension to 1024 for quick checks. The Unity
runtime and its supporting files are not included in the repository.

For a waist-up portrait of Solomiia and Maksym, add `--pair` to both the
measure.py and stage.mjs commands. The framing primitive has zero area and
keeps the viewer aimed at shoulder height without cutting off geometry.
In the same WebGL viewer use 33 wheel steps inwards before the 4K capture.
