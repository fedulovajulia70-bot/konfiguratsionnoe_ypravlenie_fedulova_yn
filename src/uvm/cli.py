"""Command-line interface for assembling YAML programs."""

import argparse
import sys
from pathlib import Path

from .assembler import format_ir, parse_program
from .codec import encode_program, format_bytes
from .errors import UvmError
from .files import check_paths, write_bytes


def assemble(args):
    """Compile YAML to binary or show only the stage 1 representation."""
    check_paths(args.source, args.output)
    instructions = parse_program(Path(args.source).read_text("utf-8-sig"))
    if args.ir_only:
        print(format_ir(instructions))
    else:
        write_bytes(args.output, encode_program(instructions))
        if args.test:
            print(format_bytes(instructions))
    print(f"Assembled instructions: {len(instructions)}")


def build_parser():
    """Define the assembler command and its documented options."""
    parser = argparse.ArgumentParser(description="UVM, variant 26")
    commands = parser.add_subparsers(dest="command", required=True)
    assembler = commands.add_parser("assemble", help="assemble a YAML program")
    assembler.add_argument("source", type=Path)
    assembler.add_argument("output", type=Path)
    assembler.add_argument("--test", action="store_true")
    assembler.add_argument("--ir-only", action="store_true")
    assembler.set_defaults(handler=assemble)
    return parser


def main(argv=None):
    """Run a subcommand and return a conventional process exit code."""
    args = build_parser().parse_args(argv)
    try:
        args.handler(args)
    except (UvmError, OSError, UnicodeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
