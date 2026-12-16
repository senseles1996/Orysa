"""Private studio transport without SSH, weights or network."""
from io import BytesIO
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/triposr"))
import worker
sys.path.pop(0)

PNG = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", 512, 1024) + bytes(9)
GLB = b"glTF" + struct.pack("<II", 2, 20) + bytes(8)


class PrivateWorkerTest(unittest.TestCase):
    @patch.object(worker, "reconstruct")
    def test_single_job(self, convert):
        convert.return_value = GLB, 0, 0
        self.assertEqual(worker.run_job(BytesIO(b"1" + PNG), None, "cpu"), GLB)
        self.assertTrue(convert.call_args.args[0].closed)
        self.assertEqual(convert.call_args.args[1:], (None, 96, "cpu", True))
        for bad in [b"", b"X" + PNG, b"1jpeg", b"1" + PNG + bytes(worker.MAX_INPUT)]:
            with self.assertRaises(ValueError):
                worker.run_job(BytesIO(bad), None, "cpu")
        convert.assert_called_once()

    @patch.object(worker.subprocess, "run")
    def test_validate_before_transfer(self, run):
        for alias in ["-V", "", "test studio", "host;test"]:
            with self.assertRaises(ValueError):
                worker.remote_job(alias, PNG, False)
        for bad in [b"jpeg", PNG[:16] + struct.pack(">I", 1025) + PNG[20:]]:
            with self.assertRaises(ValueError):
                worker.remote_job("studio", bad, True)
        run.assert_not_called()

    @patch.object(worker.subprocess, "run")
    def test_binary_protocol(self, run):
        run.return_value.stdout = GLB
        self.assertEqual(worker.remote_job("studio", PNG, False), GLB)
        self.assertEqual(run.call_args.kwargs["input"], b"0" + PNG)
        command = run.call_args.args[0]
        self.assertEqual(command[-2:], ["studio", "orysa-triposr"])
        self.assertIn("-oStrictHostKeyChecking=yes", command)
        for bad in [GLB[:-1], b"error", bytes(20)]:
            run.return_value.stdout = bad
            with self.assertRaises(RuntimeError):
                worker.remote_job("studio", PNG, False)
        run.side_effect = subprocess.TimeoutExpired("ssh", 240)
        with self.assertRaises(RuntimeError):
            worker.remote_job("studio", PNG, False)
