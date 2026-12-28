"""Byte parity for the opcode pair selection shared by WSC04 and WSC05."""

import os
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wsc04
import wsc_native


def pack(functions, limit=8):
    return wsc04._apply_ops_bpe(functions, list(range(224, 240)), max_active=limit)


class PairWorkerFallback(unittest.TestCase):
    def test_disabled_and_missing_helper(self):
        funcs = [[b"a", b"b"] * 21_000]
        with patch.dict(os.environ, WEBCRAFT_WSC_NATIVE="0"):
            expected = pack(funcs, 1)
            self.assertEqual(expected, (bytes([224]) * 21_000, [(224, b"ab")]))
        with patch.object(wsc_native, "executable", return_value=Path(__file__) / "missing"):
            with patch.dict(os.environ, WEBCRAFT_WSC_NATIVE="auto"):
                self.assertEqual(pack(funcs, 1), expected)
            with patch.dict(os.environ, WEBCRAFT_WSC_NATIVE="1"):
                with self.assertRaises(RuntimeError):
                    pack(funcs, 1)


class PairWorkerParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if wsc_native.executable("bpe") is None:
            raise unittest.SkipTest("Native pair worker disabled or Rust host compiler unavailable")

    def compare(self, funcs, limit=8):
        with patch.dict(os.environ, WEBCRAFT_WSC_NATIVE="0"):
            expected = pack(funcs, limit)
        with patch.dict(os.environ, WEBCRAFT_WSC_NATIVE="1"):
            self.assertEqual(pack(funcs, limit), expected)
        return expected[1]

    def test_pairs_tie_by_first_occurrence(self):
        # Assign A a lower token ID, then encounter BA first in the second function.
        funcs = [[b"A"], [b"B", b"A"] * 21_000 + [b"B"]]
        self.assertEqual(self.compare(funcs, 1), [(224, b"BA")])
        funcs[1].append(b"A")
        self.assertEqual(self.compare(funcs, 1), [(224, b"BA")])

    def test_top_64_cutoff(self):
        # Only the 65th pair has enough savings. Equal counts exclude it.
        funcs = [[bytes([2*i]), bytes([2*i+1])] * 4_000 for i in range(64)]
        funcs.append([b"abcd", b"efgh"] * 4_000)
        self.assertEqual(self.compare(funcs), [])
        funcs[-1].extend([b"abcd", b"efgh"])
        self.assertEqual(self.compare(funcs, 1), [(224, b"abcdefgh")])

    def test_singles_function_boundaries_and_self_pairs(self):
        funcs = [[b"abcd"], [b"efgh"]] * 10_000
        self.assertEqual(len(self.compare(funcs)), 2)
        self.assertTrue(self.compare([[b"A"] * 90_001]))

    def test_strided_sample_and_retired_rules(self):
        funcs = [[b"A", b"B"] * 5, [b"C"]] * 16_000
        self.assertTrue(self.compare(funcs))
        self.assertEqual(self.compare([[], [b"cold"], []]), [])

    def test_sparse_hot_ids_keep_pair_parity(self):
        # The native worker must avoid a huge dense table for sparse IDs.
        binary = wsc_native.executable("bpe")
        ids = [0xF00000, 0xF00001] * 2_000
        hot = [0xF00000, 0xF00001]
        request = struct.pack("=I", len(ids))
        request += struct.pack("=" + "I" * len(ids), *ids)
        request += b"P" + struct.pack("=I" + "I" * len(hot), len(hot), *hot)
        result = subprocess.run([binary], input=request, capture_output=True, check=True)
        expected = struct.pack("=I", 2)
        expected += struct.pack("=III", hot[0], hot[1], 2_000)
        expected += struct.pack("=III", hot[1], hot[0], 1_999)
        self.assertEqual(result.stdout, expected)


if __name__ == "__main__":
    unittest.main()
