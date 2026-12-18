"""Run in Unreal Editor via Tools > Execute Python Script.
Import the three GLB atlases into a fresh folder without replacing existing assets.
Requires the Interchange glTF translator and Python Editor Script Plugin.
"""
from pathlib import Path
import unreal

source = Path(__file__).resolve().parents[2] / "static" / "models"
destination = "/Game/Orysa/SS27"
if unreal.EditorAssetLibrary.does_directory_exist(destination):
    raise RuntimeError(f"Use a new import folder. {destination} already exists.")
jobs = []
for sheet in (0, 1, 2):
    path = source / f"runway-{sheet}.glb"
    if not path.is_file():
        raise RuntimeError("Run scripts/decode_assets.py before importing.")
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(path))
    task.set_editor_property("destination_path", f"{destination}/Sheet{sheet}")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", False)
    task.set_editor_property("save", True)
    jobs.append(task)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(jobs)
for job in jobs:
    imported = job.get_editor_property("imported_object_paths")
    if not imported:
        raise RuntimeError("Check Interchange settings and the Unreal import log.")
    unreal.log(f"SS27 imported {list(imported)}")
