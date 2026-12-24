"""Private Blender 4.3 build step for an authorised Mixamo motion.

From the project root, using an FBX Binary exported Without Skin:
blender -b --factory-startup --python-exit-code 1 \
    -P tools/runway/pack_mixamo_gesture.py -- /private/Clap.fbx Clapping

Only the transformed, metre-normalised 21-channel in-app bank changes.
Do not publish FBXs, raw keys, standalone data files, or intermediate poses.
"""
import argparse
import base64
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

BANK = Path(__file__).resolve().parents[2] / "static/runway-moves.js"
FPS = 30
JOINTS = ['Pelvis', 'Spine', 'Chest', 'Neck', 'Head'] + [
    f'{joint}_{side}'
    for side in ('L', 'R')
    for joint in ('Collar', 'Shoulder', 'Elbow', 'Wrist', 'Hip', 'Knee', 'Foot', 'Toe')
]


def read_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1
    bpy.ops.import_scene.fbx(filepath=str(path.resolve(strict=True)), use_anim=True,
                             use_image_search=False, ignore_leaf_bones=False,
                             automatic_bone_orientation=False)
    rigs = [obj for obj in scene.objects if obj.type == 'ARMATURE']
    if len(rigs) != 1 or any(obj.type == 'MESH' for obj in scene.objects):
        raise ValueError('Expected one FBX armature exported Without Skin')
    rig = rigs[0]
    if not rig.animation_data or len(bpy.data.actions) != 1:
        raise ValueError('Expected one animation take')
    start, end = rig.animation_data.action.frame_range
    if not .3 <= (end-start)/FPS <= 60:
        raise ValueError('Unexpected gesture duration')

    # Fold Spine1 into the Spine2 world rotation, omit facial/finger tracks.
    names = ['Hips', 'Spine', 'Spine2', 'Neck', 'Head']
    parent = [-1, 0, 1, 2, 3]
    for side in ('Left', 'Right'):
        j = len(names)
        names.extend(side + key for key in ('Shoulder', 'Arm', 'ForeArm', 'Hand',
                                              'UpLeg', 'Leg', 'Foot', 'ToeBase'))
        parent.extend((2, j, j+1, j+2, 0, j+4, j+5, j+6))
    bones = {o.name.split(':')[-1]: o for o in rig.pose.bones}
    required = {*names, 'HeadTop_End', 'LeftHandMiddle1', 'RightHandMiddle1'}
    if missing := required.difference(bones):
        raise ValueError('Missing source bones: ' + ', '.join(sorted(missing)))
    space = Matrix.Rotation(-math.pi / 2, 4, 'X') @ rig.matrix_world
    bind = {key: space @ bone.bone.matrix_local for key, bone in bones.items()}
    height = (bind['HeadTop_End'].translation - bind['LeftToeBase'].translation).y
    if not .8 < height < 3:
        raise ValueError('Check model units and bind pose')
    adjust = [Quaternion() for _ in names]
    for sign, j, side in ((1, 6, 'Left'), (-1, 14, 'Right')):
        # The local bank has arms hanging down, whereas Mixamo uses a T.
        # Rotate actual rest vectors to retain the performer’s wrist roll.
        for i, tip, offset in [(j, side+'ForeArm', (sign*.033,-.163,-.011)),
                               (j+1, side+'Hand', (sign*.006,-.152,.034)),
                               (j+2, side+'HandMiddle1', (sign*.005,-.09,.018))]:
            direction = bind[tip].translation - bind[names[i]].translation
            adjust[i] = Vector(offset).rotation_difference(direction)
    transforms = [bind[n].to_quaternion().inverted() @ adjust[i] for i, n in enumerate(names)]
    rows = []
    for frame in range(round(start), round(end)+1):
        scene.frame_set(frame)
        poses = [space @ bones[n].matrix for n in names]
        world = [p.to_quaternion() @ correction for p, correction in zip(poses, transforms)]
        q = [world[p].inverted() @ world[i] if p >= 0 else world[i] for i,p in enumerate(parent)]
        pos = (poses[0].translation - bind['Hips'].translation) / height
        rows.append((pos, q))
    return rows


def pack(rows):
    # The runtime uses periodic B-splines and expects a duplicate final key.
    # A mismatched recording needs a quiet eased return between the two ends.
    p0, q0 = rows[0]
    p1, q1 = rows[-1]
    arc = max(2*math.acos(min(1, abs(a.dot(b)))) for a,b in zip(q0, q1))
    gap = (p1-p0).length
    if arc < .09 and gap < .01:
        rows.pop()
    else:
        count = max(9, math.ceil(arc/.071), math.ceil(gap/.01))
        for i in range(1, count):
            t = i/count
            w = t*t*(3-2*t)
            rows.append((p1.lerp(p0,w), [a.slerp(b,w) for a,b in zip(q1,q0)]))
    # Preserve excursions, never let a long travelling take overflow int8.
    centre = Vector((max(p[j] for p,q in rows)+min(p[j] for p,q in rows))*.5 for j in range(3))
    scale = min(1, .145/max(.001, max(max(abs((p-centre).x),abs((p-centre).z)) for p,q in rows)))
    data = bytearray()
    for pos, rotations in [*rows, rows[0]]:
        relative = (pos-centre)*scale
        values = [relative.x*700, 0, relative.z*730]
        for q in rotations:
            q.normalize()
            values.extend(v*127 for v in (q.x,q.y,q.z,q.w))
        data.extend(max(-127,min(127,round(v))) & 255 for v in values)
    return base64.b64encode(data).decode('ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('key', type=str)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9-]{1,60}', args.key):
        raise ValueError('Invalid action name')
    text = BANK.read_text()
    match = re.search(r'^const bank = (.*);$', text, re.MULTILINE)
    bank = json.loads(match[1])
    if bank['joints'] != JOINTS:
        raise ValueError('Unexpected skeleton')
    if args.key in {'Salsa','HipHop','Idle','Waving','Waving-Gesture','Walking-InPlace'}:
        raise ValueError('Choose a new key to preserve the original runway bank')
    rows = read_fbx(args.input)
    print(args.key, len(rows), 'frames')
    bank['clips'][args.key] = pack(rows)
    blob = json.dumps(bank, separators=(',', ':'))
    BANK.write_text(text[:match.start(1)]+blob+text[match.end(1):])
    print(args.key, len(rows), 'playback keys at', FPS, 'fps')


if __name__ == '__main__':
    main()
