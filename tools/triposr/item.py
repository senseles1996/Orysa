"""Offline TripoSR conversion for a single approved product image."""
import argparse
import hashlib
from pathlib import Path

HASHES = {
    "config.yaml": "74ca708ce086bf68e97709ea6b3d91f14717921c04691e84043f0eb8fcc68e62",
    "model.ckpt": "429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee",
}


def verify(weights):
    for name, digest in HASHES.items():
        with (weights / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected TripoSR file: {name}")


def solid_preview(mesh, resolution):
    """Close tiny gaps on a single solid product, not on layered garments."""
    import numpy as np
    from scipy.ndimage import binary_closing, binary_fill_holes
    from scipy.spatial import cKDTree
    from trimesh.voxel.ops import matrix_to_marching_cubes

    pitch = max(mesh.extents) / resolution
    grid = mesh.voxelized(pitch)
    mask = binary_closing(np.pad(grid.matrix, 4), iterations=2)
    result = matrix_to_marching_cubes(binary_fill_holes(mask), pitch=pitch)
    result.apply_translation(grid.translation - 4 * pitch)
    result = max(result.split(only_watertight=False), key=lambda part: part.area)
    nearest = cKDTree(mesh.vertices).query(result.vertices)[1]
    result.visual.vertex_colors = mesh.visual.vertex_colors[nearest]
    return result


def load_model(weights, device):
    verify(weights)
    from tsr.system import TSR

    model = TSR.from_pretrained(str(weights), "config.yaml", "model.ckpt").eval().to(device)
    model.renderer.set_chunk_size(8192)
    return model


def reconstruct(source, weights, resolution, device, solid, *, loader=load_model):
    from PIL import Image, ImageOps
    with Image.open(source, formats=["JPEG", "PNG", "WEBP"]) as raw:
        if raw.width * raw.height > 16_000_000 or raw.is_animated:
            raise ValueError("Use a single still image up to 16 MP")
        image = ImageOps.exif_transpose(raw).convert("RGBA")
    bounds = image.getchannel("A").getbbox()
    if not bounds:
        raise ValueError("Empty foreground")
    image = image.crop(bounds)
    image.thumbnail((512, 512), Image.Resampling.LANCZOS)
    size = round(max(image.size) / 0.85)
    frame = Image.new("RGB", (size, size), (127, 127, 127))
    frame.paste(image, ((size-image.width)//2, (size-image.height)//2), image)

    model = loader(weights, device)
    import torch
    from tsr.utils import to_gradio_3d_orientation

    with torch.inference_mode():
        codes = model([frame], device=device)
        mesh = model.extract_mesh(codes, True, resolution=resolution)[0]
    mesh = to_gradio_3d_orientation(mesh)
    if mesh.is_empty or not len(mesh.faces):
        raise ValueError("No surface found")
    from trimesh.smoothing import filter_taubin
    if solid:
        mesh = solid_preview(mesh, resolution)
    filter_taubin(mesh, iterations=10)
    # TripoSR predicts display RGB. glTF COLOR_0 stores linear components.
    import numpy as np
    rgba = mesh.visual.vertex_colors.copy()
    rgb = rgba[:, :3].astype(np.float32) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    rgba[:, :3] = np.rint(linear * 255).astype(np.uint8)
    mesh.visual.vertex_colors = rgba
    data = mesh.export(file_type="glb", include_normals=True)
    return data, len(mesh.vertices), len(mesh.faces)


def convert(source, output, weights, resolution, device, solid):
    if output.suffix.lower() != ".glb" or output.exists():
        raise ValueError("Choose a new .glb path")
    data, vertices, faces = reconstruct(source, weights, resolution, device, solid)
    with output.open("xb") as stream:
        stream.write(data)
    print(f"{output}: {vertices} vertices, {faces} triangles, {len(data)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--solid", action="store_true", help="Close gaps on one solid item")
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--resolution", type=int, choices=[64, 96, 128, 192], default=96)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    convert(**vars(parser.parse_args()))
