# Modular wardrobe for Marta, Denys, Solomiia and Maksym

The four closet GLBs are runtime packs for `static/portrait-player.js`.
Each pack contains one actor with the original animation, three tops, four
bottoms and three pairs of shoes. A generic GLB viewer will draw all the garments at
once unless it filters the metadata below.

| Actor | Slot | Look 0 | Look 1 | Look 2 |
|---|---|---|---|---|
| Marta | top | Original jacket and shirt | Solomiia hoodie | Cropped hoodie with knitted diamond bands and shortened collar |
| Marta | bottom | Original slim jeans | Solomiia flares with raised front hems | Recut, tapered denim |
| Marta | shoes | Original low trainers | Denys trainers refitted to the female rig | Refitted mp05 high-tops |
| Denys | top | Original jacket and undershirt | mp03 V-neck knit | mp05 pocket tee with contrast cuffs |
| Denys | bottom | Original cargo pants | mp03 jeans | mp05 trousers |
| Denys | shoes | Original trainers | mp05 high-tops | Marta low trainers refitted to the male rig |
| Solomiia | top | Original hoodie | Marta jacket and shirt | Cropped knit with diamond bands |
| Solomiia | bottom | Original flares | Marta slim jeans | Tapered denim |
| Solomiia | shoes | Original low trainers | Refitted Denys trainers | Refitted mp05 high-tops |
| Maksym | top | Original long sleeve | Denys jacket and undershirt | Pocket tee with contrast cuffs |
| Maksym | bottom | Original jeans | Denys cargo pants | mp05 trousers |
| Maksym | shoes | Original trainers | mp05 high-tops | Refitted low trainers |

All four actors also have **bottom look 3**, the light cuffed jeans from
the ARPI sample, fitted separately to the female and male skeletons.

## Runtime contract

Read `extras.orysaSlot` and `extras.orysaLook` on each node or mesh.
Three.js exposes these as `userData`. Show a tagged piece only when its
slot's selected number equals its look. Use zero for every initial selection.
Keep untagged items visible. A top includes its own exposed body geometry
and may have multiple outer layers. Apply skin corrections through the shared
`AvatarBody` material. For sole tracking, bind the currently visible
`outfit_shoes` mesh.

The generator appends missing neckline vertices without changing original
landmark indices. It also adds weighted inner ankle surfaces for short cuffs.
The source scans contain only partly exposed bodies. These assets support
the supplied garments and do not implement unrestricted clothes removal,
arbitrary body fitting, or cloth simulation. Extreme poses and sizing may
produce intersections.

## Inputs and rights

The inputs in `static/models` are marta.glb, solomiia.glb, denys.glb, mp03.glb,
mp05.glb and maksym.glb. See the [MetaPerson build notes](../metaperson/README.md)
and [Avatar SDK Unity rendering sample](https://github.com/avatarsdk/metaperson-unity-rendering-sample/tree/7c0e72b8ec285adc2ea579c40df030ef191f8fbc).
Keep [the Avatar SDK notice](../../../static/portrait-AvatarSDK-LICENSE.txt)
with the derivatives and retain the existing Orysa garment notices.
The added knit patterns, sleeve bands, shape edits and ankle linings are
generated locally. The generator does not fetch any assets.

The jeans in bottom look 3 come from [ARPI LOD1](https://github.com/avatarsdk/metaperson-loader-unity/tree/a8d7b2242c5a5efc5c3bc1f4ee2eb9935f36e70b/Samples~/MetaPersonLoaderPointCloudSample/Assets/AvatarSDK/MetaPerson/PointCloudLoadingSample/Models/LOD1/Outfits/ARPILOD1).
Keep [the 2023 Avatar SDK notice](../../../static/portrait-Quest-LICENSE.txt)
with these derivatives. The extractor uses the complete model folder,
checks the source GLB and texture hashes and retains only the jeans geometry
and the 1024 × 1024 color and normal maps.

## Rebuild

Run from the project root with the six decoded inputs present. The build
was tested with Node 24. The commands use a temporary directory for dependencies.

```bash
set -eu
models="$PWD/static/models"
work=$(mktemp -d)
cp tools/runway/wardrobe/{build,pair,arpi,verify}.mjs "$work/"
cd "$work"
npm install --no-audit --no-fund @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 @gltf-transform/functions@4.5.1 sharp@0.35.6 gltf-validator@2.0.0-dev.3.10
git clone --filter=blob:none --no-checkout https://github.com/avatarsdk/metaperson-loader-unity.git sdk
arpi='Samples~/MetaPersonLoaderPointCloudSample/Assets/AvatarSDK/MetaPerson/PointCloudLoadingSample/Models/LOD1/Outfits/ARPILOD1'
git -C sdk restore --source=a8d7b2242c5a5efc5c3bc1f4ee2eb9935f36e70b --worktree -- "$arpi" LICENSE.md
node build.mjs "$models"
node pair.mjs "$models"
node arpi.mjs "$models" "sdk/$arpi/outfit_ARPI_LOD1.glb"
node verify.mjs "$models"
```

The base generator builds `marta-closet.glb` and `denys-closet.glb`. The pair
generator uses those packs and the original Solomiia and Maksym files to build
`solomiia-closet.glb` and `maksym-closet.glb` on their native rigs. The
ARPI extractor adds the jeans to each pack. The verifier checks all 36
combinations per actor, the original head landmark
order, every animation sampler, joint and morph names, and Khronos validation
errors. Generated tangent space and the nested skinned-mesh hierarchy can
produce nonfatal warnings. The build leaves the six source files unchanged.

## Surface detail and offline material import

Marta and Denys use locally generated, mipmapped 128×128 tiles on clothing
without authored metallic/roughness maps. Knit, canvas, twill and leather
share one tile per finish per actor. Existing normal maps stay intact.
No model weights, remote inference, or extra GLB requests are involved.

For a licensed material baked to the original garment UVs (for example an
authorized SUPRA-Tex export after rebaking), run from the repository root
with Python and Pillow installed:

    python tools/runway/wardrobe/import_pbr.py static/models/marta-closet.glb donor.glb preview.glb outfit_top_look2 --donor-mesh 0

Use a trusted local binary GLB with an embedded metallic/roughness texture.
The donor must have the same index order and UV0 layout. The tool rejects
incompatible unwraps, never overwrites a file, and only writes a local
preview. It retains the closet's albedo, normals, skeleton and animations.
It does not run SUPRA-Tex or grant rights to model outputs. See
https://github.com/Supra-3D/SUPRA-Tex/blob/main/docs/weights.md for the
separate model terms. Check the rights to each asset before distribution.

After decoding the assets, run the synthetic-map round trip with
`python -m unittest discover -s tests -p 'test_wardrobe_*.py'`.

## Shared collection, IDs 3–7 (2026-12-27)

The original looks 0–2 are unchanged. The five shared tops are **fisherman
knit (3), cardigan (4), athletic track top (5), business buttoned top (6),
and premium herringbone jacket-inspired top (7)**. Their geometry uses each rig family's proven native long-sleeve topology
and corresponding body cuts. The CC0 fisherman pattern supplies an outward-only
fit adjustment of up to 16 mm to the torso; native neckline/cuff vertices and
weights remain intact. A complete external-mesh retarget was rejected after
visible neck and cuff intersections in real renderer tests. The added
plackets, pockets, buttons, collars and lapels have actual triangles and
normalized four-influence skinning, anchored to the underlying top. The
outfit presets can combine these with existing bottoms and shoes.

[Source attribution, licence and SHA-256 for the original OBJ and scanned
maps](collection-provenance.json). Original maps are 4K CC0 Poly Haven JPEGs;
the embedded mobile atlases are 1152px JPEG, with a neutralized diffuse
scan, OpenGL normal scan and packed G=roughness/B=0 channels. This avoids
shipping the massive source scans or requesting textures from third parties
at runtime. The existing avatar asset notices continue to apply.

Build offline using the **unmodified, decoded looks-0–2 closets** as input.
Place the original verified scans at
`TEXTURE_DIR/<asset>/<asset>_{diff,nor_gl,rough}_4k.jpg`. All URLs and hashes
are listed in the provenance JSON. Python requires NumPy, SciPy, Pillow.
Run from the repository root:

```sh
python tools/runway/wardrobe/build_collections.py \
  --closets ORIGINAL_MODELS_DIR \
  --textures TEXTURE_DIR \
  --fisherman tools/runway/wardrobe/sources/fisherman.obj \
  --output GENERATED_MODELS_DIR
```

Use the original Git-tracked closet packs as the base and package the generated
full GLBs separately:

```sh
python scripts/wardrobe_appendix.py --generated GENERATED_MODELS_DIR
python -m unittest discover -s tests -p test_shared_wardrobe_assets.py
python scripts/decode_assets.py
```

The final pack lives under `assets-b64/wardrobe-appendix/`. The existing
`assets-b64/static/models/*-closet.glb.b64.part*` files are the original base;
do **not** replace them with the extended GLBs. The release decoder validates
the archive, original GLB SHA-256, and exact reconstructed output SHA-256,
then rebuilds the complete GLBs locally. Shared BIN spans (including identical
PBR images) are stored once. No external dependencies or services are
needed at decode time. The legacy generator's optional raw base64 output is
not the release packaging path.

The input and output directories must be different. Re-run this command
against the original closets (not previously extended ones). The program
does not create or replace any base avatar, style 0–2 materials, skeletal
joints, bottom garments, shoes, hair, or server settings.
