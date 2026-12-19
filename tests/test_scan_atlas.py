"""Check the offline scan packer without any downloaded scans or user photos."""
from importlib.util import find_spec
from io import BytesIO
import unittest


@unittest.skipUnless(all(find_spec(m) for m in ('numpy', 'scipy', 'PIL')),
                     'requires the offline runway build tools')
class ScanAtlasTests(unittest.TestCase):
    def test_only_background_in_reach_is_padded(self):
        import numpy as np
        from tools.runway.scan_atlas import pad_face

        depth = np.full((5, 40), -1.e4)
        depth[:, 20:22] = .04
        rgb = np.zeros((*depth.shape, 3), dtype=np.uint8)
        rgb[:, 20] = (65, 61, 76)  # Real surface matching the background colour
        rgb[:, 21] = (189, 115, 98)
        original, z = rgb.copy(), depth.copy()
        padded = pad_face(rgb, depth)
        np.testing.assert_array_equal(rgb, original)
        np.testing.assert_array_equal(depth, z)
        np.testing.assert_array_equal(padded[:, 20:22], original[:, 20:22])
        np.testing.assert_array_equal(padded[:, 4], original[:, 20])
        np.testing.assert_array_equal(padded[:, 37], original[:, 21])
        np.testing.assert_array_equal(padded[:, :4], original[:, :4])
        np.testing.assert_array_equal(padded[:, 38:], original[:, 38:])
        for constant in (-1.e4, 0):
            np.testing.assert_array_equal(pad_face(rgb, np.full_like(depth, constant)), rgb)

    def test_slanted_jaw_after_jpeg_and_downsampling(self):
        import numpy as np
        from PIL import Image
        from tools.runway.scan_atlas import pad_face
        from tools.runway.check_scan_seams import report, seam_samples

        y, x = np.mgrid[:512, :512]
        depth = np.where(y > 390 + (x - 143) / 6, -1.e4, .037)
        skin = (193, 135, 98)
        rgb = np.full((*depth.shape, 3), skin, np.uint8)
        rgb[depth < -1] = (65, 61, 76)
        # Two triangles share exactly one edge in 3D. One side samples the
        # body texture, the other the same jaw edge in the projected island.
        xyz = np.array([[0, .87, .01], [.04, .88, .01], [.02, .85, .01],
                        [.04, .88, .01], [0, .87, .01], [.02, .92, .01]])
        uv = np.array([[214, 122], [334, 142], [234, 200],
                       [263.5, 2458.5], [143.5, 2438.5], [200.5, 2325.5]]) / (2048, 2560)
        samples = seam_samples(xyz, uv, np.array([[0, 1, 2], [5, 3, 4]]))
        self.assertEqual(samples.shape, (2, 4, 2))

        def measure(pixels):
            atlas = Image.new('RGB', (2048, 2560), skin)
            atlas.paste(Image.fromarray(pixels), (0, 2048))
            stream = BytesIO()
            atlas.save(stream, format='JPEG', quality=91, subsampling=0)
            with Image.open(stream) as decoded:
                return report(decoded, samples)

        self.assertGreater(measure(rgb)[-1]['mean'], 15)
        for level in measure(pad_face(rgb, depth)):
            self.assertLess(level['p95'], 2, level)
