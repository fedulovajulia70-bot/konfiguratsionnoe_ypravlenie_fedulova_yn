"""Verify exact PDF bytes, bit boundaries and corrupt binary rejection."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from uvm.codec import (  # noqa: E402
    decode_instruction,
    decode_program,
    encode_instruction,
    encode_program,
    format_bytes,
)
from uvm.errors import UvmError  # noqa: E402
from uvm.spec import OPERATIONS, Instruction  # noqa: E402


class CodecTests(unittest.TestCase):
    """Use hard-coded specification examples as independent reference data."""

    def test_specification_bytes(self):
        """Match all four byte sequences exactly, in both directions."""
        cases = [
            ("LOAD_CONST", 480, bytes.fromhex("33 E0 01")),
            ("READ_MEM", 590, bytes.fromhex("E3 4E 02")),
            ("WRITE_MEM", 519, bytes.fromhex("1E 07 02")),
            ("BITREVERSE", 704, bytes.fromhex("2B C0 02")),
        ]
        for name, operand, expected in cases:
            with self.subTest(name=name):
                instruction = Instruction(name, operand)
                self.assertEqual(encode_instruction(instruction), expected)
                self.assertEqual(decode_instruction(expected), instruction)

    def test_all_operand_values_roundtrip(self):
        """Exercise every legal B value for every instruction format."""
        for name, spec in OPERATIONS.items():
            for operand in range(1 << spec.operand_bits):
                instruction = Instruction(name, operand)
                self.assertEqual(
                    decode_instruction(encode_instruction(instruction)),
                    instruction,
                )

    def test_corrupt_program(self):
        """Reject unknown opcodes, truncated commands and reserved bits."""
        for data in (
            b"\x00\x00\x00", b"\x33", b"\x33\x00",
            bytes.fromhex("33 00 02"), bytes.fromhex("E3 00 80"),
            bytes.fromhex("1E 00 04"), bytes.fromhex("2B 00 04"),
        ):
            with self.subTest(data=data):
                with self.assertRaises(UvmError):
                    decode_program(data)

    def test_program_and_format(self):
        """Preserve command order and display uppercase padded bytes."""
        program = [Instruction("LOAD_CONST", 480)]
        self.assertEqual(decode_program(encode_program(program)), program)
        self.assertEqual(format_bytes(program), "0x33, 0xE0, 0x01")
        self.assertEqual(decode_program(b""), [])


if __name__ == "__main__":
    unittest.main()
