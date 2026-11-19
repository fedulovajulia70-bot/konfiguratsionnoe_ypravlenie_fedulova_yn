"""Encode and decode fixed-size little-endian UVM instructions."""

from .errors import UvmError
from .spec import (
    INSTRUCTION_BYTES,
    OPCODE_BITS,
    OPCODE_MASK,
    OPCODE_NAMES,
    Instruction,
)


def encode_instruction(instruction):
    """Place A in bits 0..7, B above it and leave reserved bits zero."""
    word = instruction.opcode | (instruction.operand << OPCODE_BITS)
    return word.to_bytes(INSTRUCTION_BYTES, byteorder="little")


def encode_program(instructions):
    """Join instructions without a header or padding between commands."""
    return b"".join(encode_instruction(item) for item in instructions)


def decode_instruction(data):
    """Validate a machine word, including its unused high bits."""
    if len(data) != INSTRUCTION_BYTES:
        raise UvmError(f"An instruction must have {INSTRUCTION_BYTES} bytes")
    word = int.from_bytes(data, byteorder="little")
    opcode = word & OPCODE_MASK
    if opcode not in OPCODE_NAMES:
        raise UvmError(f"Unknown opcode: {opcode}")
    return Instruction(OPCODE_NAMES[opcode], word >> OPCODE_BITS)


def decode_program(data):
    """Decode a complete binary program and identify corrupt byte offsets."""
    if len(data) % INSTRUCTION_BYTES:
        raise UvmError("Binary length must be a multiple of 3 bytes")
    instructions = []
    for offset in range(0, len(data), INSTRUCTION_BYTES):
        try:
            instruction = decode_instruction(
                data[offset:offset + INSTRUCTION_BYTES]
            )
        except UvmError as error:
            raise UvmError(f"Byte offset {offset}: {error}") from error
        instructions.append(instruction)
    return instructions


def format_bytes(instructions):
    """Show one hexadecimal byte sequence per instruction, as in the PDF."""
    return "\n".join(
        ", ".join(f"0x{byte:02X}" for byte in encode_instruction(item))
        for item in instructions
    )
