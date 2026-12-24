# Studio catalogue thumbnails

Start the local WebGL renderer in Chromium from the repository root with Playwright installed. The generator serves only the local checkout. No profile, camera or user scans are used.

```sh
python tools/runway/catalogue/previews.py static closet 15 16 17 25
python tools/runway/catalogue/previews.py static faces 15 16 17 18 19 22 23 24 25 26 27
```

Set `CHROMIUM` to an executable if needed. Rebuild the affected sheet when a mesh, pose, camera framing or order changes. The picker fetches one WebP sheet for the current actor and section. It never requests the unused actors' sheets.

* `closet-{id}.webp` has four columns. Rows are tops, bottoms, shoes, hair and preset looks. IDs start at zero. Empty cells are intentional. The view hides other garments for isolated clothing and fits the whole mannequin for presets. Presets leave the user's hairstyle and hair colour unchanged.
* `faces-{id}.webp` shows neutral and twenty poses in order, seven columns per row. Live poses use the same expression IDs. Portraits use the original hair and outfit so a change of clothes does not require re-rendering the thumbnail sheet.
* Keep the notices in `ASSETS_LICENSES.md` with these materials. IDs 20 and 21 are reserved for local previews, excluded from the release, and resolve to Denys for previously stored settings.

Run `python e2e/metaperson_starters.py` and `python e2e/metaperson_emotions.py` for skinned meshes and expressions. Run `PYTHONPATH=.:tests python e2e/profile_model.py` for the local account, favourite, visitor and saved profile flow.
