"""Assemble, execute and verify the three required vector examples."""

import json
from pathlib import Path

from .assembler import parse_program
from .codec import encode_program
from .errors import UvmError
from .files import check_paths, write_bytes
from .machine import Machine

ROOT = Path(__file__).resolve().parents[2]
SOURCE_START = 100
RESULT_START = 200
VECTOR_LENGTH = 6
CASE_COUNT = 3


def run_example(index, output_dir):
    """Create the actual binary and dump, then compare with stored answers."""
    name = f"vector_{index}"
    source = ROOT / "examples" / f"{name}.yaml"
    expected_path = ROOT / "examples" / "expected" / f"{name}.json"
    expected = json.loads(expected_path.read_text("utf-8"))
    binary = output_dir / f"{name}.bin"
    dump_path = output_dir / f"{name}.json"
    for target in (binary, dump_path):
        check_paths(source, target)
        check_paths(expected_path, target)
    code = encode_program(parse_program(source.read_text("utf-8")))
    write_bytes(binary, code)
    machine = Machine().run(binary.read_bytes())
    actual = {
        "source": machine.memory[SOURCE_START:SOURCE_START + VECTOR_LENGTH],
        "result": machine.memory[RESULT_START:RESULT_START + VECTOR_LENGTH],
    }
    if actual != expected or machine.stack:
        raise UvmError(f"Example {name}: memory differs from the reference")
    dump = machine.dump(SOURCE_START, RESULT_START + VECTOR_LENGTH - 1)
    write_bytes(dump_path, (json.dumps(dump, indent=2) + "\n").encode("utf-8"))
    return {"name": name, **actual, "instructions": len(machine.instructions)}


def run_demo(args):
    """Save three dumps and a report, printing verified vector results."""
    results = []
    for index in range(1, CASE_COUNT + 1):
        result = run_example(index, args.output_dir)
        results.append(result)
        print(f"{result['name']}: {result['source']} -> {result['result']}")
    report = json.dumps(results, indent=2) + "\n"
    write_bytes(args.output_dir / "report.json", report.encode("utf-8"))
    print(f"Verified examples: {len(results)}")
