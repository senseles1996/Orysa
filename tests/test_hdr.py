"""HDR не входить у стрічку: вона SDR Rec.709, без тонального стискання."""

import os
import unittest

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")

import app as social_app


def nclx(transfer: int, primaries: int = 1) -> bytes:
    payload = (b"nclx" + primaries.to_bytes(2, "big") + transfer.to_bytes(2, "big")
               + b"\x00\x01" + b"\x00")
    box = (8 + len(payload)).to_bytes(4, "big") + b"colr" + payload
    return b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2" + box


class HdrTest(unittest.TestCase):
    def test_pq_and_hlg_are_hdr_but_rec709_and_p3_are_not(self):
        self.assertTrue(social_app.video_is_hdr(nclx(16, 9)))
        self.assertTrue(social_app.video_is_hdr(nclx(18, 9)))
        self.assertFalse(social_app.video_is_hdr(nclx(1, 1)))
        self.assertFalse(social_app.video_is_hdr(nclx(13, 12)))
        self.assertFalse(social_app.video_is_hdr(nclx(1, 9)))


if __name__ == "__main__":
    unittest.main()
