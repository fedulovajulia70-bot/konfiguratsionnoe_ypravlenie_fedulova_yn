"""Check YAML validation and all specification field examples."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from uvm.assembler import format_ir, parse_program  # noqa: E402
from uvm.errors import UvmError  # noqa: E402
from uvm.spec import OPERATIONS, Instruction  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class AssemblerTests(unittest.TestCase):
    """Test both the documented language and malformed inputs."""

    def test_specification_fields(self):
        """Produce precisely the A and B fields from the PDF."""
        source = (ROOT / "examples/specification.yaml").read_text("utf-8")
        self.assertEqual(
            format_ir(parse_program(source)),
            "A=51, B=480\nA=227, B=590\nA=30, B=519\nA=43, B=704",
        )

    def test_operand_boundaries(self):
        """Accept the endpoints and reject overflow and invalid types."""
        for name, spec in OPERATIONS.items():
            for value in (0, (1 << spec.operand_bits) - 1):
                with self.subTest(name=name, value=value):
                    self.assertEqual(Instruction(name, value).operand, value)
            for value in (-1, 1 << spec.operand_bits, True, 1.5, "1"):
                with self.subTest(name=name, value=value):
                    with self.assertRaises(UvmError):
                        Instruction(name, value)

    def test_invalid_yaml_and_schema(self):
        """Reject unsafe YAML, duplicate fields and ambiguous instructions."""
        cases = [
            "", "{}", "[", "- 1", "- op: UNKNOWN",
            "- {op: LOAD_CONST}",
            "- {op: LOAD_CONST, value: 1, other: 2}",
            "- {op: LOAD_CONST, value: 1, value: 2}",
            "- {op: LOAD_CONST, value: true}",
            "- {op: [], value: 1}", "- {1: 2}",
            "!!python/object/apply:os.system ['echo unsafe']",
        ]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(UvmError):
                    parse_program(source)

    def test_empty_program(self):
        """Allow an explicitly empty sequence."""
        self.assertEqual(parse_program("[]"), [])


if __name__ == "__main__":
    unittest.main()
