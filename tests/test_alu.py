"""Check the selected fixed-width bitreverse semantics and VM behavior."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from uvm.alu import reverse_bits  # noqa: E402
from uvm.assembler import parse_program  # noqa: E402
from uvm.codec import encode_program  # noqa: E402
from uvm.errors import UvmError  # noqa: E402
from uvm.machine import Machine  # noqa: E402
from uvm.spec import WORD_MAX, Instruction  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class AluTests(unittest.TestCase):
    """Use known 32-bit patterns, including values beyond immediates."""

    def test_known_patterns(self):
        """Leading zero bits participate in the reversal."""
        cases = {
            0: 0, 1: 0x80000000, 2: 0x40000000, 3: 0xC0000000,
            0x80000000: 1, 0xFFFFFFFF: 0xFFFFFFFF,
            0x12345678: 0x1E6A2C48, 511: 0xFF800000,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(reverse_bits(value), expected)
                self.assertEqual(reverse_bits(expected), value)

    def test_invalid_words(self):
        """Reject signed values, overflow, booleans and fractions."""
        for value in (-1, WORD_MAX + 1, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(UvmError):
                    reverse_bits(value)

    def test_example_program(self):
        """Read the operand through a stack address and write the result."""
        source = (ROOT / "examples/bitreverse.yaml").read_text("utf-8")
        machine = Machine().run(encode_program(parse_program(source)))
        self.assertEqual(machine.memory[100], 13)
        self.assertEqual(machine.memory[200], 2952790016)
        self.assertEqual(machine.stack, [])

    def test_in_place_reversal(self):
        """Allow source and destination to be the same data cell."""
        program = [
            Instruction("LOAD_CONST", 1), Instruction("WRITE_MEM", 100),
            Instruction("LOAD_CONST", 100), Instruction("BITREVERSE", 100),
            Instruction("LOAD_CONST", 100), Instruction("BITREVERSE", 100),
        ]
        machine = Machine().run(encode_program(program))
        self.assertEqual(machine.memory[100], 1)

    def test_underflow_and_invalid_indirect_addresses(self):
        """Reject an empty stack and 32-bit values used as bad addresses."""
        with self.assertRaisesRegex(UvmError, "underflow"):
            Machine().execute(Instruction("BITREVERSE", 0))
        for name in ("READ_MEM", "BITREVERSE"):
            machine = Machine()
            machine.stack.append(WORD_MAX)
            with self.subTest(name=name):
                with self.assertRaisesRegex(UvmError, "address out of range"):
                    machine.execute(Instruction(name, 0))


if __name__ == "__main__":
    unittest.main()
