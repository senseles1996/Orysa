"""Run in an empty OrysaStudio UE 5.6 editor using Execute Python Script.
Imports local GLBs only. No credentials, HTTP calls or editor startup actions.
"""
from pathlib import Path
import unreal as ue

SOURCE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())) / "SourceArt"
DEST = "/Game/Orysa/SS27"
PERSONAL = (SOURCE / "Orysa-Model.glb").is_file()
CAST = (("Model", 0),) if PERSONAL else (("Mila", -128), ("Sofia", 0), ("Leo", 128))
FPS, END = 24, 24*12
V = ue.Vector
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
assets = ue.EditorAssetLibrary
tools = ue.AssetToolsHelpers.get_asset_tools()


def spawn(kind, label, xyz, rotation=None):
    obj = actors.spawn_actor_from_class(kind, V(*xyz), rotation or ue.Rotator())
    if obj is None:
        raise RuntimeError(f"Could not place {label}")
    obj.set_actor_label(label)
    return obj


def import_actor(name):
    folder = DEST + "/" + name
    task = ue.AssetImportTask()
    for key, value in {
        "filename": str(SOURCE / f"Orysa-{name}.glb"),
        "destination_path": folder, "automated": True,
        "replace_existing": False, "save": True,
    }.items():
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    files = [assets.load_asset(p) for p in assets.list_assets(folder, recursive=True)]
    mesh = next((a for a in files if isinstance(a, ue.SkeletalMesh)), None)
    clips = [a for a in files if isinstance(a, ue.AnimSequence)]
    if not mesh or not clips:
        raise RuntimeError(f"Interchange needs skeletal mesh and animation import enabled for {name}")
    idle = next((a for a in clips if "idle" in a.get_name().lower()), clips[0])
    walk = next((a for a in clips if "stride" in a.get_name().lower()), None)
    if PERSONAL and (walk is None or walk == idle):
        raise RuntimeError("The Orysa model needs both Idle and Stride tracks")
    portrait = next((a for a in clips if any(key in a.get_name().lower()
                     for key in ("gesture", "nod", "glance", "wave", "smile"))), idle)
    return mesh, idle, walk, portrait


def stage():
    cube = assets.load_asset("/Engine/BasicShapes/Cube.Cube")
    for label, at, size in (("Platform", (0,0,-8), (12,14,.16)),
                            ("Backdrop", (220,0,245), (.14,14,5))):
        obj = spawn(ue.StaticMeshActor, label, at)
        comp = obj.get_component_by_class(ue.StaticMeshComponent)
        comp.set_static_mesh(cube)
        obj.set_actor_scale3d(V(*size))
    for label, at, kelvin, power in [
        ("Key",(-245,-210,245),4300,115),
        ("Fill",(-150,235,155),7800,46),
        ("Rim",(145,-40,220),3200,155),
    ]:
        rot = ue.MathLibrary.find_look_at_rotation(V(*at), V(0,0,100))
        light = spawn(ue.RectLight, label, at, rot).get_component_by_class(ue.RectLightComponent)
        light.set_mobility(ue.ComponentMobility.MOVABLE)
        light.set_editor_property("use_temperature", True)
        light.set_temperature(kelvin)
        light.set_source_width(205)
        light.set_source_height(135)
        light.set_intensity(power)


def camera(seq, label, location, aim, start, stop, cuts):
    rot = ue.MathLibrary.find_look_at_rotation(V(*location), V(*aim))
    obj = spawn(ue.CineCameraActor, label, location, rot)
    comp = obj.get_cine_camera_component()
    comp.set_editor_property("current_focal_length", 40.0)
    comp.set_editor_property("constrain_aspect_ratio", False)
    focus = ue.CameraFocusSettings()
    focus.set_editor_property("focus_method", ue.CameraFocusMethod.DISABLE)
    comp.set_editor_property("focus_settings", focus)
    binding = seq.add_possessable(obj)
    section = cuts.add_section()
    section.set_range(start, stop)
    section.set_camera_binding_id(seq.get_binding_id(binding))


def build():
    for name, _ in CAST:
        if not (SOURCE / f"Orysa-{name}.glb").is_file():
            raise FileNotFoundError(f"Missing {name}. Use the packaged project with SourceArt.")
    if assets.does_directory_exist(DEST):
        raise RuntimeError(f"{DEST} already exists. Open a fresh project copy to preserve the old render.")
    if ue.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("Save your current map first.")
    if not levels.new_level(DEST + "/Showroom"):
        raise RuntimeError("Could not create the studio map")
    seq = tools.create_asset("SS27", DEST, ue.LevelSequence, ue.LevelSequenceFactoryNew())
    seq.set_display_rate(ue.FrameRate(FPS, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(END)
    stage()
    for name, y in CAST:
        mesh, idle, walk, portrait = import_actor(name)
        actor = spawn(ue.SkeletalMeshActor, name, (0,y,0))
        comp = actor.get_component_by_class(ue.SkeletalMeshComponent)
        comp.set_skeletal_mesh_asset(mesh)
        if PERSONAL:
            actor.set_editor_property("tags", [ue.Name("OrysaInteractive")])
            comp.set_mobility(ue.ComponentMobility.MOVABLE)
            comp.set_animation_mode(ue.AnimationMode.ANIMATION_SINGLE_NODE)
            # Keep a serialized reference for Play In Editor outside Sequencer.
            anim=comp.get_editor_property("animation_data")
            anim.set_editor_property("anim_to_play",idle)
            anim.set_editor_property("saved_looping",True)
            anim.set_editor_property("saved_playing",True)
            anim.set_editor_property("saved_play_rate",1.0)
            comp.set_editor_property("animation_data",anim)
        origin, extent = actor.get_actor_bounds(False)
        if extent.z < 1:
            raise RuntimeError(f"Invalid bounds for {name}")
        factor = (93 if name=="Leo" else 89) / extent.z
        actor.set_actor_scale3d(V(factor, factor, factor))
        actor.set_actor_location(V(0, y, (extent.z-origin.z)*factor), False, False)
        track = seq.add_possessable(actor).add_track(ue.MovieSceneSkeletalAnimationTrack)
        for first, last, clip in [(0,96,idle), (96,192,walk or idle), (192,END,portrait)]:
            section = track.add_section()
            params = ue.MovieSceneSkeletalAnimationParams()
            params.set_editor_property("animation", clip)
            section.set_editor_property("params", params)
            section.set_range(first, last)
    cuts = seq.add_track(ue.MovieSceneCameraCutTrack)
    camera(seq, "Group", (-550,0,104), (0,0,93), 0,96,cuts)
    camera(seq, "Walk", (-425,-45,78), (0,0,93), 96,192,cuts)
    camera(seq, "Portrait", (-156,12,159), (0,0,147), 192,END,cuts)
    if not levels.save_current_level() or not assets.save_loaded_asset(seq, False):
        raise RuntimeError("Could not save showroom or sequence")
    ue.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq)
    ue.log("SS27 ready for inspection. Preview the motion and framing before rendering.")


if __name__ == "__main__":
    build()
