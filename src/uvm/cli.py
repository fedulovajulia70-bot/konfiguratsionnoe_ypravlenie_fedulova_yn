"""Command-line interface for assembling, executing and verifying programs."""

import argparse
import json
import sys
from pathlib import Path

from .assembler import format_ir, parse_program
from .codec import encode_program, format_bytes
from .demo import run_demo
from .errors import UvmError
from .files import check_paths, write_bytes
from .machine import Machine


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


def interpret(args):
    """Run binary code and save the requested inclusive memory range."""
    check_paths(args.source, args.output)
    machine = Machine()
    machine.dump(args.start, args.end)
    machine.run(Path(args.source).read_bytes())
    dump = json.dumps(machine.dump(args.start, args.end), indent=2) + "\n"
    write_bytes(args.output, dump.encode("utf-8"))
    print(f"Executed instructions: {len(machine.instructions)}")
    print(f"Memory dump: {args.output}")


def add_interpreter(commands):
    """Register the interpreter paths and inclusive dump range."""
    interpreter = commands.add_parser("interpret", help="run binary code")
    interpreter.add_argument("source", type=Path)
    interpreter.add_argument("output", type=Path)
    interpreter.add_argument("--start", type=int, required=True)
    interpreter.add_argument("--end", type=int, required=True)
    interpreter.set_defaults(handler=interpret)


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
    add_interpreter(commands)
    demo = commands.add_parser("demo", help="verify three six-element vectors")
    demo.add_argument("--output-dir", type=Path, default=Path("output/demo"))
    demo.set_defaults(handler=run_demo)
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
