"""Instruction formats from the variant 26 specification."""

from dataclasses import dataclass

from .errors import UvmError

INSTRUCTION_BYTES = 3
OPCODE_BITS = 8
OPCODE_MASK = (1 << OPCODE_BITS) - 1
WORD_BITS = 32
WORD_MAX = (1 << WORD_BITS) - 1
MEMORY_SIZE = 1 << 16


@dataclass(frozen=True)
class Operation:
    """Describe the opcode and unsigned operand field of an instruction."""

    opcode: int
    operand_name: str
    operand_bits: int


OPERATIONS = {
    "LOAD_CONST": Operation(51, "value", 9),
    "READ_MEM": Operation(227, "offset", 15),
    "WRITE_MEM": Operation(30, "address", 10),
    "BITREVERSE": Operation(43, "address", 10),
}
OPCODE_NAMES = {spec.opcode: name for name, spec in OPERATIONS.items()}


@dataclass(frozen=True)
class Instruction:
    """Store a validated operation name and its B field."""

    name: str
    operand: int

    def __post_init__(self):
        """Reject unsupported operations and values outside the bit field."""
        if self.name not in OPERATIONS:
            raise UvmError(f"Unknown instruction: {self.name}")
        bits = OPERATIONS[self.name].operand_bits
        if type(self.operand) is not int:
            raise UvmError(f"{self.name}: operand must be an integer")
        if not 0 <= self.operand < 1 << bits:
            raise UvmError(
                f"{self.name}: operand must be in 0..{(1 << bits) - 1}"
            )

    @property
    def opcode(self):
        """Return field A of this instruction."""
        return OPERATIONS[self.name].opcode
