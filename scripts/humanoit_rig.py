"""Humanoit v1 semantic rig inventory, not a geometry or licensing verdict.

Only explicit, case-sensitive role aliases are accepted. No facial images,
network, inferred bones or runtime loading. Output indices can seed a later
retargeter, but transforms, bind poses and morph deltas still need validation.
"""
from collections import defaultdict

BONES = {
    "hips": "Hips", "spine": "Spine", "chest": "Spine1",
    "upper_chest": "Spine2", "neck": "Neck", "head": "Head",
}
for side in ("Left", "Right"):
    for role, name in (
        ("eye", "Eye"), ("shoulder", "Shoulder"), ("upper_arm", "Arm"),
        ("forearm", "ForeArm"), ("hand", "Hand"), ("thigh", "UpLeg"),
        ("shin", "Leg"), ("foot", "Foot"), ("toe", "ToeBase"),
    ):
        BONES[f"{side.lower()}_{role}"] = side + name
    for finger in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        for segment in range(1, 4):
            BONES[f"{side.lower()}_{finger.lower()}_{segment}"] = f"{side}Hand{finger}{segment}"

FACE = ("jawOpen", "mouthClose", "eyeBlinkLeft", "eyeBlinkRight",
        "mouthSmileLeft", "mouthSmileRight", "browInnerUp", "browDownLeft",
        "browDownRight", "eyeLookUpLeft", "eyeLookUpRight", "eyeLookDownLeft",
        "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight",
        "eyeLookOutLeft", "eyeLookOutRight", "mouthPucker",
        "mouthPressLeft", "mouthPressRight", "mouthRollLower",
        "mouthUpperUpLeft", "mouthUpperUpRight", "cheekSquintLeft",
        "cheekSquintRight", "noseSneerLeft", "noseSneerRight")


def rig_contract(doc):
    nodes, skins = doc.get("nodes", []), doc.get("skins", [])
    issues = []
    def index(i, values):
        return type(i) is int and 0 <= i < len(values)
    parents = {}
    for i, node in enumerate(nodes):
        children = node.get("children", [])
        if not isinstance(children, list):
            raise ValueError("invalid node children")
        for child in children:
            if not index(child, nodes):
                raise ValueError("invalid child index")
            if child in parents:
                raise ValueError("multiple node parents")
            parents[child] = i
    # Walk parent chains iteratively, detecting cycles even without a scene root.
    roots = {}
    for node in range(len(nodes)):
        trail, seen = [], set()
        cur = node
        while cur not in roots and cur in parents:
            if cur in seen:
                raise ValueError("cyclic node hierarchy")
            seen.add(cur)
            trail.append(cur)
            cur = parents[cur]
        root = roots.get(cur, cur)
        roots[cur] = root
        roots.update((i, root) for i in trail)

    if len(skins) != 1:
        issues.append("expected_one_skin")
    by_name = defaultdict(list)
    joints = skins[0].get("joints", []) if len(skins) == 1 else []
    if not isinstance(joints, list) or any(not index(i, nodes) for i in joints):
        raise ValueError("invalid joint index")
    if len(set(joints)) != len(joints):
        raise ValueError("duplicate joint index")
    if len({roots[i] for i in joints}) > 1:
        issues.append("disconnected_joints")
    for i in joints:
        name = nodes[i].get("name")
        if isinstance(name, str):
            by_name[name].append(i)
    roles, missing, ambiguous = {}, [], []
    for role, name in BONES.items():
        hits = by_name[name]
        if len(hits) == 1:
            roles[role] = hits[0]
        elif hits:
            ambiguous.append(role)
        else:
            missing.append(role)
    # Require the expected ancestor, allowing twist/intermediate joints.
    chains = [("hips","spine"), ("spine","chest"), ("chest","upper_chest"),
              ("upper_chest","neck"), ("neck","head")]
    for side in ("left", "right"):
        for chain in (("upper_chest", f"{side}_shoulder", f"{side}_upper_arm",
                       f"{side}_forearm", f"{side}_hand"),
                      ("hips", f"{side}_thigh", f"{side}_shin", f"{side}_foot", f"{side}_toe"),
                      ("head", f"{side}_eye")):
            chains.extend(zip(chain, chain[1:]))
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            chain = [f"{side}_hand", *(f"{side}_{finger}_{i}" for i in range(1,4))]
            chains.extend(zip(chain, chain[1:]))
    for parent, child in chains:
        if parent not in roles or child not in roles:
            continue
        cur = roles[child]
        while cur in parents and cur != roles[parent]:
            cur = parents[cur]
        if cur != roles[parent]:
            issues.append("unexpected_ancestry:" + child)

    # The named head mesh is explicit, not a guessed face based on image data.
    meshes, accessors = doc.get("meshes", []), doc.get("accessors", [])
    head = [i for i, mesh in enumerate(meshes) if mesh.get("name") == "AvatarHead"]
    controls = {}
    if len(head) != 1:
        issues.append("expected_one_head_mesh")
    else:
        mesh = meshes[head[0]]
        names = mesh.get("extras", {}).get("targetNames", [])
        primitives = mesh.get("primitives", [])
        if (not isinstance(names, list) or any(not isinstance(n, str) for n in names)
                or len(set(names)) != len(names)):
            issues.append("invalid_target_names")
        elif not primitives or any(len(p.get("targets", [])) != len(names) for p in primitives):
            issues.append("morph_count_mismatch")
        else:
            for i, name in enumerate(names):
                if name not in FACE:
                    continue
                # The actual position accessor must exist and match the base
                # vertex count. We do not inspect the delta values here.
                if all(index(p.get("attributes", {}).get("POSITION"), accessors)
                       and index(p["targets"][i].get("POSITION"), accessors)
                       and accessors[p["targets"][i]["POSITION"]].get("type") == "VEC3"
                       and accessors[p["targets"][i]["POSITION"]].get("count", 0) > 0
                       and accessors[p["targets"][i]["POSITION"]]["count"]
                           == accessors[p["attributes"]["POSITION"]].get("count")
                       for p in primitives):
                    controls[name] = {"mesh": head[0], "target": i}
    return {"schema": "orysa-humanoit-rig/1", "bone_roles": roles,
            "missing_bones": missing, "ambiguous_bones": ambiguous,
            "face_controls": controls, "missing_face_controls": [n for n in FACE if n not in controls],
            "issues": issues, "structural_match": not (issues or missing or ambiguous),
            "face_contract_complete": all(n in controls for n in FACE),
            "production_ready": False, "rights_review": "required"}


def transfer_expression(source, target, weights):
    """Retarget a dense head morph frame by meaning, never by index alone.

    Returns sparse destination weights for a neutral destination head. Unsupported
    nonzero controls are reported, never guessed from other facial movements.
    """
    import math
    for rig in (source, target):
        if rig.get("schema") != "orysa-humanoit-rig/1" or not rig.get("structural_match"):
            raise ValueError("incompatible rig")
    if not isinstance(weights, (list, tuple)) or any(
            type(w) not in (int, float) or not 0 <= w <= 1 or not math.isfinite(w) for w in weights):
        raise ValueError("expected normalized facial weights")
    result, missing = [], []
    for name in FACE:
        origin = source["face_controls"].get(name)
        if origin is None:
            continue
        if origin["target"] >= len(weights):
            raise ValueError("incomplete source frame")
        value = weights[origin["target"]]
        dest = target["face_controls"].get(name)
        if dest:
            result.append({**dest, "weight": value})
        elif value:
            missing.append(name)
    return {"channels": result, "unsupported_active": missing}


def transfer_sequence(source, target, frames):
    """Map timestamped normalized face frames, in milliseconds, onto a neutral head.

    Exponential smoothing follows elapsed time. Blinks and jaw motion need a
    shorter response than brows. Reset after a gap instead of replaying stale poses.
    """
    import math
    response = {binding["target"]: (12 if name.startswith("eyeBlink") else
                                  22 if name == "jawOpen" else 55)
                for name, binding in target["face_controls"].items()}
    previous, last = {}, None
    for at, weights in frames:
        if type(at) not in (int, float) or not 0 <= at <= 2**53 or (last is not None and at <= last):
            raise ValueError("expected increasing nonnegative frame timestamps")
        mapped = transfer_expression(source, target, weights)
        if last is not None and at - last <= 250:
            for channel in mapped["channels"]:
                index = channel["target"]
                alpha = -math.expm1(-(at - last) / response[index])
                channel["weight"] = previous[index] + alpha * (channel["weight"] - previous[index])
        previous = {c["target"]: c["weight"] for c in mapped["channels"]}
        last = at
        yield {"time_ms": at, **mapped}
