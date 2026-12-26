"""Colour padding for frontal UV islands in the offline scan packer."""
from scipy.ndimage import distance_transform_edt


def pad_face(rgb, depth, radius=16):
    """Extend only the background next to the face before JPEG and mip filtering.

    The renderer marks uncovered texels with depth -1e4. Test depth instead
    of colour, since clothing or hair can match the background. Never alter
    the cached projection, visibility mask or the colour sampled for hands.
    """
    missing = depth < -1
    if not missing.any() or missing.all():
        return rgb
    distance, nearest = distance_transform_edt(missing, return_indices=True)
    border = missing & (distance <= radius)
    padded = rgb.copy()
    padded[border] = rgb[tuple(nearest[:, border])]
    return padded
