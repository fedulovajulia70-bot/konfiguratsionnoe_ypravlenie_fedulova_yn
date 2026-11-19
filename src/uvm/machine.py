"""Execute stack instructions using separate code and data memory."""

from .alu import reverse_bits
from .codec import decode_program
from .errors import UvmError
from .spec import INSTRUCTION_BYTES, MEMORY_SIZE, WORD_BITS, WORD_MAX


class Machine:
    """Model zero-initialized 32-bit data cells and an independent stack."""

    def __init__(self):
        """Create a clean machine with no loaded instructions."""
        self.memory = [0] * MEMORY_SIZE
        self.stack = []
        self.instructions = ()
        self.pc = 0

    def pop(self):
        """Remove the stack top or report an invalid program."""
        if not self.stack:
            raise UvmError("Stack underflow")
        return self.stack.pop()

    def check_address(self, address):
        """Reject data addresses outside the allocated memory."""
        if type(address) is not int or not 0 <= address < MEMORY_SIZE:
            raise UvmError(f"Memory address out of range: {address}")

    def load_const(self, operand):
        """Push an unsigned immediate value onto the stack."""
        self.stack.append(operand)

    def read_mem(self, operand):
        """Replace the stack address with the value at address + offset."""
        address = self.pop() + operand
        self.check_address(address)
        self.stack.append(self.memory[address])

    def write_mem(self, operand):
        """Pop a value and store it at the absolute destination address."""
        self.check_address(operand)
        value = self.pop()
        if type(value) is not int or not 0 <= value <= WORD_MAX:
            raise UvmError(f"Value does not fit a {WORD_BITS}-bit word")
        self.memory[operand] = value

    def bitreverse(self, operand):
        """Pop a source address and store its reversed word at B."""
        self.check_address(operand)
        address = self.pop()
        self.check_address(address)
        self.memory[operand] = reverse_bits(self.memory[address])

    def execute(self, instruction):
        """Dispatch one decoded instruction and attach execution context."""
        handlers = {
            "LOAD_CONST": self.load_const,
            "READ_MEM": self.read_mem,
            "WRITE_MEM": self.write_mem,
            "BITREVERSE": self.bitreverse,
        }
        try:
            if instruction.name not in handlers:
                raise UvmError(f"Not implemented: {instruction.name}")
            handlers[instruction.name](instruction.operand)
        except UvmError as error:
            raise UvmError(
                f"Byte offset {self.pc} ({instruction.name}): {error}"
            ) from error

    def run(self, data):
        """Reset data/stack, decode separate code and execute until EOF."""
        instructions = tuple(decode_program(data))
        self.memory = [0] * MEMORY_SIZE
        self.stack.clear()
        self.instructions = instructions
        self.pc = 0
        for instruction in self.instructions:
            self.execute(instruction)
            self.pc += INSTRUCTION_BYTES
        return self

    def dump(self, start, end):
        """Return a JSON-compatible dump of the inclusive address range."""
        self.check_address(start)
        self.check_address(end)
        if start > end:
            raise UvmError("Dump start must not exceed dump end")
        return {
            "start": start,
            "end": end,
            "word_bits": WORD_BITS,
            "memory": {
                str(address): self.memory[address]
                for address in range(start, end + 1)
            },
        }
