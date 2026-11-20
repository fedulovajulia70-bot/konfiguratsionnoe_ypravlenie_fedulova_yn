"""Exercise the real CLI, files, memory dumps and failure exit statuses."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "src/main.py"
VECTOR_INSTRUCTION_COUNT = 24


def run_cli(*args):
    """Run the public entry point in a fresh process."""
    return subprocess.run(
        [sys.executable, str(MAIN), *(str(arg) for arg in args)],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        timeout=20, check=False,
    )


class CliTests(unittest.TestCase):
    """Verify user-visible behavior rather than only internal functions."""

    def test_specification_cli(self):
        """Write all twelve expected bytes and support stage 1 output."""
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "spec.bin"
            source = ROOT / "examples/specification.yaml"
            result = run_cli("assemble", source, binary, "--ir-only")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(binary.exists())
            self.assertIn("A=51, B=480", result.stdout)
            result = run_cli("assemble", source, binary, "--test")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("0x33, 0xE0, 0x01", result.stdout)
            self.assertEqual(
                binary.read_bytes(),
                bytes.fromhex("33 E0 01 E3 4E 02 1E 07 02 2B C0 02"),
            )

    def test_three_vectors_end_to_end(self):
        """Assemble YAML, execute binary and compare saved JSON to answers."""
        with tempfile.TemporaryDirectory() as directory:
            for index in range(1, 4):
                with self.subTest(index=index):
                    self.check_vector(index, Path(directory))

    def check_vector(self, index, directory):
        """Verify one complete source-to-binary-to-JSON pipeline."""
        name = f"vector_{index}"
        source = ROOT / "examples" / f"{name}.yaml"
        reference = ROOT / "examples/expected" / f"{name}.json"
        expected = json.loads(reference.read_text("utf-8"))
        binary, dump = directory / f"{name}.bin", directory / f"{name}.json"
        result = run_cli("assemble", source, binary)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(binary.read_bytes()), 72)
        result = run_cli(
            "interpret", binary, dump, "--start", 100, "--end", 205
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads(dump.read_text("utf-8"))
        self.assertEqual(actual["word_bits"], 32)
        memory = actual["memory"]
        self.assertEqual(len(memory), 106)
        self.assertEqual(
            [memory[str(i)] for i in range(100, 106)], expected["source"]
        )
        self.assertEqual(
            [memory[str(i)] for i in range(200, 206)], expected["result"]
        )
        self.assertTrue(all(memory[str(i)] == 0 for i in range(106, 200)))

    def test_demo(self):
        """Generate and validate all required artifacts with one command."""
        with tempfile.TemporaryDirectory() as directory:
            result = run_cli("demo", "--output-dir", directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Verified examples: 3", result.stdout)
            report = json.loads(
                (Path(directory) / "report.json").read_text("utf-8")
            )
            self.assertEqual(len(report), 3)
            self.assertTrue(all(
                item["instructions"] == VECTOR_INSTRUCTION_COUNT
                for item in report
            ))

    def test_failed_execution_preserves_output(self):
        """Do not replace an existing dump when bytecode or execution fails."""
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "bad.bin", Path(directory) / "x"
            target.write_text("previous result", encoding="utf-8")
            for data in (b"\x00", bytes.fromhex("1E 00 00")):
                source.write_bytes(data)
                result = run_cli(
                    "interpret", source, target, "--start", 0, "--end", 0
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("Error:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(target.read_text("utf-8"), "previous result")

    def test_bad_paths_and_arguments(self):
        """Protect input files and reject invalid ranges and CLI syntax."""
        source = ROOT / "examples/specification.yaml"
        result = run_cli("assemble", source, source)
        self.assertEqual(result.returncode, 1)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "dump.json"
            result = run_cli(
                "interpret", "missing.bin", target,
                "--start", 5, "--end", 4,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("start must not exceed", result.stderr)
            self.assertFalse(target.exists())
        self.assertEqual(run_cli("interpret").returncode, 2)


if __name__ == "__main__":
    unittest.main()
