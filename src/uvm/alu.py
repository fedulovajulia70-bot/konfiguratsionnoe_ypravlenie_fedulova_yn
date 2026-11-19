"""Unsigned 32-bit arithmetic and logical operations."""

from .errors import UvmError
from .spec import WORD_BITS, WORD_MAX


def reverse_bits(value):
    """Reverse all 32 bits, including leading zeros, of an unsigned word."""
    if type(value) is not int or not 0 <= value <= WORD_MAX:
        raise UvmError(f"bitreverse requires an unsigned {WORD_BITS}-bit word")
    result = 0
    for _ in range(WORD_BITS):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result
