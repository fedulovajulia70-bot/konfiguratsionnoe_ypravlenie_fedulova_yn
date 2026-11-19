"""Safely parse YAML assembly into a validated intermediate representation."""

import yaml

from .errors import UvmError
from .spec import OPERATIONS, Instruction


class UniqueKeyLoader(yaml.SafeLoader):
    """Use safe YAML construction and reject duplicate mapping keys."""

    def construct_mapping(self, node, deep=False):
        """Build a mapping without silently replacing a repeated field."""
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise UvmError("YAML keys must be strings")
            if key in result:
                raise UvmError(f"Duplicate YAML key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def parse_instruction(record):
    """Validate one YAML mapping against its instruction schema."""
    if not isinstance(record, dict):
        raise UvmError("An instruction must be a YAML mapping")
    name = record.get("op")
    if not isinstance(name, str) or name not in OPERATIONS:
        raise UvmError(f"Unknown instruction: {name!r}")
    operand_name = OPERATIONS[name].operand_name
    if set(record) != {"op", operand_name}:
        raise UvmError(f"{name}: expected only op and {operand_name}")
    return Instruction(name, record[operand_name])


def parse_program(text):
    """Parse a YAML sequence and report the index of an invalid command."""
    try:
        records = yaml.load(text, Loader=UniqueKeyLoader)
    except yaml.YAMLError as error:
        raise UvmError(f"Invalid YAML: {error}") from error
    if not isinstance(records, list):
        raise UvmError("The program must be a YAML sequence (use [] if empty)")
    instructions = []
    for index, record in enumerate(records, start=1):
        try:
            instructions.append(parse_instruction(record))
        except UvmError as error:
            raise UvmError(f"Instruction {index}: {error}") from error
    return instructions


def format_ir(instructions):
    """Format the intermediate representation as fields A and B."""
    return "\n".join(
        f"A={instruction.opcode}, B={instruction.operand}"
        for instruction in instructions
    )
