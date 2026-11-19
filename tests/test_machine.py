"""Check actual stack and data-memory behavior, including array copying."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from uvm.assembler import parse_program  # noqa: E402
from uvm.codec import encode_program  # noqa: E402
from uvm.errors import UvmError  # noqa: E402
from uvm.machine import Machine  # noqa: E402
from uvm.spec import MEMORY_SIZE, Instruction  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def execute(*instructions):
    """Run a small binary program on a new machine."""
    return Machine().run(encode_program(instructions))


class MachineTests(unittest.TestCase):
    """Verify semantics independently of the command-line interface."""

    def test_copy_array(self):
        """Execute the stage 3 example and preserve its source array."""
        source = (ROOT / "examples/copy_array.yaml").read_text("utf-8")
        machine = Machine().run(encode_program(parse_program(source)))
        expected = [1, 2, 3, 10, 255, 511]
        self.assertEqual(machine.memory[100:106], expected)
        self.assertEqual(machine.memory[200:206], expected)
        self.assertEqual(machine.stack, [])
        self.assertEqual(machine.pc, 90)

    def test_stack_order_and_read_offset(self):
        """A read pops its base; a write pops the most recent value."""
        machine = execute(
            Instruction("LOAD_CONST", 123), Instruction("WRITE_MEM", 105),
            Instruction("LOAD_CONST", 7), Instruction("LOAD_CONST", 100),
            Instruction("READ_MEM", 5), Instruction("WRITE_MEM", 200),
        )
        self.assertEqual(machine.memory[200], 123)
        self.assertEqual(machine.stack, [7])

    def test_underflow(self):
        """Report the faulty command and byte offset on an empty stack."""
        for name in ("READ_MEM", "WRITE_MEM"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(UvmError, "offset 0.*underflow"):
                    execute(Instruction(name, 0))

    def test_address_boundaries_and_dump(self):
        """Include both endpoints and reject negative or inverted ranges."""
        machine = Machine()
        self.assertEqual(machine.dump(0, 0)["memory"], {"0": 0})
        last = MEMORY_SIZE - 1
        self.assertEqual(machine.dump(last, last)["memory"], {str(last): 0})
        for start, end in ((-1, 0), (0, MEMORY_SIZE), (2, 1)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(UvmError):
                    machine.dump(start, end)

    def test_reset_and_separate_code(self):
        """Running again resets memory and never modifies decoded code."""
        machine = execute(
            Instruction("LOAD_CONST", 51), Instruction("WRITE_MEM", 0)
        )
        self.assertEqual(machine.memory[0], 51)
        self.assertEqual(
            machine.instructions[0], Instruction("LOAD_CONST", 51)
        )
        machine.run(b"")
        self.assertEqual(machine.memory[0], 0)
        self.assertEqual(machine.stack, [])
        self.assertEqual(machine.instructions, ())


if __name__ == "__main__":
    unittest.main()
