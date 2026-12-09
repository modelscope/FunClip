import ast
import logging
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


def load_runner():
    source_path = ROOT / "funclip" / "videoclipper.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    runner = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "runner"
    )
    namespace = {"logging": logging, "os": os, "sys": sys}
    # Exercise the real format check without importing model and video dependencies.
    exec(compile(ast.Module(body=[runner], type_ignores=[]), str(source_path), "exec"), namespace)
    return namespace["runner"]


class UnsupportedFormatTests(unittest.TestCase):
    def test_unsupported_extension_logs_supported_formats_and_exits(self):
        runner = load_runner()
        with self.assertLogs(level="ERROR") as logs, self.assertRaises(SystemExit) as result:
            runner(
                stage=1,
                file="notes.txt",
                sd_switch="no",
                output_dir="unused",
                dest_text="",
                dest_spk="",
                start_ost=0,
                end_ost=0,
                output_file=None,
            )

        self.assertEqual(result.exception.code, 1)
        message = logs.records[0].getMessage()
        self.assertIn("Unsupported file format: notes.txt", message)
        self.assertIn(".wav", message)
        self.assertIn(".mp4", message)


if __name__ == "__main__":
    unittest.main()
