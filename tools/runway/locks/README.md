# Interchangeable hair for the starter cast

All four hair-only files use the same joint names, order, bind matrices and units as their corresponding MetaPerson rigs. The loader binds each mesh to the live character's skeleton under AvatarRoot. Keep the original haircut on the character for style 0. The integer `extras.style` on each alternate node and mesh identifies the remaining styles.

| Character | Style 1 | Style 2 | Style 3 |
| --- | --- | --- | --- |
| Marta | Fitted ponytail from mp08 with new neck, chest and head weights | Yaryna's fitted crown and twin woven plaits | Shoulder-length side fringe from Unity model 4 |
| Denys | Swept-back cut refitted from mp05 | Eleven original three-strand rows fitted to his head surface | Side fringe from Unity model 4, shortened to suit the collar |
| Solomiia | Chestnut waves fitted from Marta | Yaryna's three-part crown and twin plaits | Original mp08 ponytail fitted to the crown, temples and nape |
| Maksym | Short curls fitted from Denys | Side part sculpted on Marta's wave cards | Side fringe from Unity model 4 adjusted to the taller head |

The longer styles have paired `PlaitRight` and `PlaitLeft` morphs, while the crown and swept-back cut use `SweepRight` and `SweepLeft`. Waves, the side fringe and the side part use `BobSweepRight` and `BobSweepLeft`. Denys's rows follow the scalp rigidly. The existing portrait material shader can tint all added meshes. The close-cropped hairline in each original face texture remains part of the face. Large, high collars may intersect the long styles in deep bends.

## Source for the fourth choice

The original [Avatar SDK Unity rendering sample, model 4](https://github.com/avatarsdk/metaperson-unity-rendering-sample/tree/7c0e72b8ec285adc2ea579c40df030ef191f8fbc/metaperson_rendering_builtin/Assets/AvatarSDK/MetaPerson/RenderingSample/Models/model4) contains the 48,345-vertex haircut. The side fringe uses its FBX mesh with the original HairCard0 colour/alpha and normal maps. Hair cards are double-sided with alpha testing for compatibility with the WebGL viewer. Orysa fits the existing mesh to each skull, adds motion targets and retains the UV layout.

The [Avatar SDK Three.js loader sample](https://github.com/avatarsdk/metaperson-loader-threejs/blob/ba6eb2505ea3e4d05874bdf7c31a4e45003653d4/public/models/sample_avatar.glb) supplies the same 37,099-vertex ponytail used for mp08. Solomiia uses the version bound to the Orysa rig with new nape and shoulder weights. Both sources have BSD 3-Clause notices in the distribution. These are two underlying assets and four fits.

## Rebuild

Use Blender 4.3.2, Node.js 22 or newer with the glTF Transform 4.5.1 packages and ImageMagick’s `convert` command to embed WebP hair textures as RGBA PNGs. From the repository root run the following in a working copy. Prepare the SDK donor once in the temporary working directory. The generator then reads only local files and replaces the generated hair GLBs after a skeleton and style check. An optional final argument of `marta`, `denys`, `solomiia` or `maksym` selects one rig.

```sh
set -eu
repo="$PWD"
workdir=$(mktemp -d)
cp tools/runway/locks/*.mjs "$workdir/"
npm install --prefix "$workdir" --no-audit --no-fund @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 @gltf-transform/functions@4.5.1 gltf-validator@2.0.0-dev.3.10
cd "$workdir"
git clone --no-checkout --filter=blob:none https://github.com/avatarsdk/metaperson-unity-rendering-sample.git sdk
rev=7c0e72b8ec285adc2ea579c40df030ef191f8fbc
model=metaperson_rendering_builtin/Assets/AvatarSDK/MetaPerson/RenderingSample/Models/model4
git -C sdk restore --source="$rev" --worktree -- LICENSE "$model/model.fbx" "$model/HairCard0_Color_1K.png" "$model/HairCard0_Normal_1K.jpg"
mkdir -p base
cp -R "sdk/$model" base/model4
blender --background --python "$repo/tools/runway/metaperson/export.py" -- 4
node prepare.mjs
node build.mjs "$repo/static/models"
node verify.mjs "$repo/static/models"
```

The generator keeps positions and shape deltas at full precision. It packs normals with KHR_mesh_quantization and preserves unit skin weights. As on the source models, glTF validators may flag the skinned nodes under AvatarRoot and tangents calculated by the renderer. No animations or copies of the body are included.

Retain the notices in [ASSETS_LICENSES.md](../../../ASSETS_LICENSES.md). Source preparation and revisions for mp08, mp05 and yaryna are documented in [the MetaPerson build notes](../metaperson/README.md). The braid geometry, scalp fitting and grey strand texture generator are local work.
