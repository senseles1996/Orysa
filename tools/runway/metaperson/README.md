# MetaPerson derivatives

The scripts recreate the two dressed male models, two female head transfers and two original stylings from the same SDK source files. Keep all three BSD-3-Clause notices with the resulting assets. The source GLBs are clothed. The source geometry does not cover every hidden body surface.

| Source | Revision | Inputs | Outputs |
|---|---|---|---|
| [Avatar SDK Unity rendering sample](https://github.com/avatarsdk/metaperson-unity-rendering-sample/tree/7c0e72b8ec285adc2ea579c40df030ef191f8fbc) | 7c0e72b | models 3 and 5 | mp03.glb, mp05.glb |
| [MetaPerson Loader for Three.js](https://github.com/avatarsdk/metaperson-loader-threejs/tree/ba6eb2505ea3e4d05874bdf7c31a4e45003653d4) | ba6eb25 | sample_avatar.glb | mp08.glb |
| [Quest movement sample](https://github.com/avatarsdk/metaperson-quest-movement-sdk-sample/tree/af7ef303a979a43dfbeda78d3f0fbc2cd763cc4f) | af7ef30 | MetaPersonFemale | mp09.glb |
| Orysa | a5196b9 | solomiia.glb and mp03.glb | yaryna.glb, maksym.glb |

Use a fresh working directory outside the repository. Set ORYSA to your checkout and SCRIPTS to this folder. Blender 4.3.2 and Node.js 20+ are expected. The inputs marta.glb and denys.glb supply motion and skinning. Face animation keys are remapped by name, preserving blinks and jaw motion.

```bash
set -eu
mkdir -p out base/model9
npm install --no-audit --no-fund @gltf-transform/core@4.5.1 @gltf-transform/functions@4.5.1 @gltf-transform/extensions@4.5.1
cp "$SCRIPTS/"*.mjs .
git clone --no-checkout --filter=blob:none https://github.com/avatarsdk/metaperson-unity-rendering-sample.git sdk
git clone --no-checkout --filter=blob:none https://github.com/avatarsdk/metaperson-loader-threejs.git loader
git clone --no-checkout --filter=blob:none https://github.com/avatarsdk/metaperson-quest-movement-sdk-sample.git quest
u=7c0e72b8ec285adc2ea579c40df030ef191f8fbc
l=ba6eb2505ea3e4d05874bdf7c31a4e45003653d4
q=af7ef303a979a43dfbeda78d3f0fbc2cd763cc4f
models=metaperson_rendering_builtin/Assets/AvatarSDK/MetaPerson/RenderingSample/Models
female=Assets/AvatarSDK/MetaPerson/QuestHandTrackingSample/Models/MetaPersonFemale
git -C sdk restore --source="$u" --worktree -- "$models/model3" "$models/model5" LICENSE
cp -R "sdk/$models/model3" "sdk/$models/model5" base/
git -C loader show "$l:public/models/sample_avatar.glb" > mp8-raw.glb
git -C loader show "$l:LICENSE.txt" > eva-license.txt
git -C quest restore --source="$q" --worktree -- "$female" LICENSE
cp "quest/$female/"*.jpg quest/LICENSE base/model9/
cp "quest/$female/MetaPersonFemale.fbx" base/model9/model.fbx
for n in 3 5 9
do
    blender -b -t 2 --factory-startup --python-exit-code 1 --python "$SCRIPTS/export.py" -- "$n"
done
cp "$ORYSA/static/models/solomiia.glb" out/
node sdk.mjs "$ORYSA/static/models/denys"
node pairs.mjs "$ORYSA/static/models/marta"
node styles.mjs out
```

Maksym’s short cut in crop.mjs follows the hairline on his own mp03 head atlas.
The crop and the scalp below it use the same texture. The studio shades the
exposed roots together with the selected hair. After regenerating maksym.glb,
rebuild his wardrobe with the pair.mjs script in ../wardrobe and refresh
portrait-25.webp from the default clothed look.

Inspect out/ using the portrait player. Preserve source notices from sdk/LICENSE, eva-license.txt and base/model9/LICENSE. The glTF validator may report non-root rig nodes and runtime-generated tangents as in the base rigs. Compare all rendered poses after a new SDK revision.


## Zlata and Taras

Copy pair-two.mjs to the Node working directory above and run
`node pair-two.mjs "$ORYSA/static/models"` after building mp03, mp05, mp09
and Solomiia. Zlata pairs an edited mp09 head with the fitted Solomiia
hair. Taras pairs an edited mp05 head with the mp03 glasses.
The unmodified inputs remain in place. Rebuild both 468-point reference
layouts with `python scripts/metaperson_atlas.py ./pair.json 26 27` and
check them against the neutral portraits before replacing atlas entries.

## Check hair textures before import

[MetaPerson Desktop export parameters](https://docs.metaperson.avatarsdk.com/js_api/)
in `hair-4k.json` request a direct LOD 1 GLB with the 4K PNG profile for the
haircut only. The template is a JSON string as required by the desktop API.
It is configuration for an authorized export. It sends no requests and
does not change existing files. Availability varies by asset.

With Pillow installed, run `python check_hair.py /path/to/export.glb` locally.
The report checks the embedded color, normal and occlusion maps used by
named hair meshes or materials. It ignores face and clothing resolution,
never fetches external references and excludes runtime-only textures.
Exit 0 requires all three maps at 4096 × 4096 on every hair primitive.
Exit 1 means a missing or smaller map. Exit 2 means invalid or unsupported
input, including files over 256 MiB, images larger than 4096 on either side
or unidentified hair. The dimensions alone do not establish native detail,
rights to redistribute, UV compatibility or rig fit.
