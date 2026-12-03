"""Validate editor queries against the pinned upstream grammar and CLI.

Set NEXTFLOW_GRAMMAR_DIR to a v0.4.1 checkout with npm dependencies installed.
"""

import os
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures"
GRAMMAR = os.environ.get("NEXTFLOW_GRAMMAR_DIR")
CAPTURE = re.compile(
    r"capture: (?:\d+ - )?([\w.]+), start: \((\d+), (\d+)\), end: \((\d+), (\d+)\)"
)


@unittest.skipUnless(GRAMMAR, "set NEXTFLOW_GRAMMAR_DIR to the pinned grammar checkout")
class QueryTests(unittest.TestCase):
    def cli(self, *args):
        result = subprocess.run(
            ["npx", "--no-install", "tree-sitter", *map(str, args)],
            cwd=GRAMMAR, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def captures(self, language, query, fixture):
        source = fixture.read_bytes()
        lines = source.splitlines(keepends=True)
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))
        output = self.cli("query", ROOT / "languages" / language / f"{query}.scm", fixture)
        captures = {}
        for match in CAPTURE.finditer(output):
            name, start_row, start_column, end_row, end_column = match.groups()
            start = offsets[int(start_row)] + int(start_column)
            end = offsets[int(end_row)] + int(end_column)
            captures.setdefault(name, []).append(source[start:end].decode())
        return captures

    def test_fixtures_parse_without_errors(self):
        for fixture in [ROOT / "examples/main.nf", *sorted(FIXTURES.iterdir())]:
            with self.subTest(fixture=fixture.name):
                self.cli("parse", "--quiet", fixture)

    def test_every_query_compiles_for_both_languages(self):
        for query in sorted((ROOT / "languages").rglob("*.scm")):
            with self.subTest(query=str(query.relative_to(ROOT))):
                self.cli("query", "--quiet", query, FIXTURES / "syntax.nf")

    def test_highlights_cover_modern_definitions_calls_and_config(self):
        for language in ["nextflow", "nextflow-config"]:
            with self.subTest(language=language):
                captures = self.captures(language, "highlights", FIXTURES / "syntax.nf")
                self.assertTrue({"ALIGN", "SUMMARIZE", "PIPE", "normalize", "legacy", "toUpperCase"}
                                .issubset(set(captures["function"])))
                self.assertTrue({"Sample", "Status", "Path", "String"}.issubset(set(captures["type"])))
                self.assertIn("question", captures["variable.parameter"])
                self.assertIn("${question}", captures["embedded"])
                config = self.captures(language, "highlights", FIXTURES / "nextflow.config")
                self.assertIn("executor", config["variable"])
                self.assertIn("withName", config["label"])

    def test_bash_injections_exclude_quotes_interpolations_preludes_and_exec(self):
        for language in ["nextflow", "nextflow-config"]:
            with self.subTest(language=language):
                captures = self.captures(language, "injections", FIXTURES / "injections.nf")
                chunks = captures["injection.content"]
                self.assertIn("touch out.txt", chunks)
                self.assertIn("echo single", chunks)
                self.assertIn("echo implicit", chunks)
                text = "".join(chunks)
                self.assertIn("echo triple", text)
                self.assertNotIn("not bash", text)
                self.assertNotIn("${message}", text)
                self.assertNotIn('"', text)
                self.assertNotIn("'", text)

    def test_outline_includes_typed_definitions_and_workflow_handlers(self):
        for language in ["nextflow", "nextflow-config"]:
            with self.subTest(language=language):
                names = self.captures(language, "outline", FIXTURES / "syntax.nf")["name"]
                self.assertCountEqual(names, [
                    "params", "Sample", "Status", "normalize", "legacy", "ALIGN",
                    "SUMMARIZE", "PIPE", "workflow", "onComplete", "onError", "output",
                ])

    def test_textobjects_cover_function_and_workflow_bodies(self):
        for language in ["nextflow", "nextflow-config"]:
            with self.subTest(language=language):
                captures = self.captures(language, "textobjects", FIXTURES / "syntax.nf")
                self.assertTrue(any("return sample.id" in body for body in captures["function.inside"]))
                self.assertTrue(any("Summarize:" in body for body in captures["function.inside"]))
                self.assertTrue(any("bams = ALIGN" in body for body in captures["class.inside"]))

    def test_indentation_covers_declarations_and_new_section_nodes(self):
        for language in ["nextflow", "nextflow-config"]:
            with self.subTest(language=language):
                captures = self.captures(language, "indents", FIXTURES / "syntax.nf")
                self.assertTrue({"input", "stage", "output", "script", "stub", "prompt",
                                 "take", "main", "emit", "publish", "onComplete", "onError"}
                                .issubset(set(captures["start"])))
                self.assertTrue(any(body.startswith("record Sample") for body in captures["indent"]))
                self.assertTrue(any(body.startswith("agent SUMMARIZE") for body in captures["indent"]))


if __name__ == "__main__":
    unittest.main()
