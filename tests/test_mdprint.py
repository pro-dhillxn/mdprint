import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from mdprint.cli import main
from mdprint.markdown import render_document


class TestPrint(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.md = self.root / "lesson.md"
        self.pdf = self.md.with_suffix(".pdf")

    def invoke(self, *args):
        with (
            patch("sys.argv", ["mdprint", str(self.md), *map(str, args)]),
            redirect_stderr(StringIO()),
            redirect_stdout(StringIO()),
        ):
            return main()

    def test_markup(self):
        self.md.write_text("""# My *notes*

- [ ] open
- [x] done

a | b
--|--
1 | 2

<script>alert(1)</script>

```python
print("hello")
```
""")
        title, html = render_document(self.md)
        self.assertEqual(title, "My notes")
        self.assertIn('class="task"', html)
        self.assertIn('class="task done"', html)
        self.assertIn("<table>", html)
        self.assertNotIn("<script>", html)
        self.assertIn("<span", html)

    def test_cutoff_is_a_real_heading(self):
        self.md.write_text(
            "# Intro\n\n```\n## debrief\n```\n\nkeep\n\n## The **Debrief**\nsecret"
        )
        _, body = render_document(self.md, "debrief")
        self.assertIn("keep", body)
        self.assertNotIn("secret", body)
        with self.assertRaisesRegex(ValueError, "not found"):
            render_document(self.md, "missing")

    def test_images_are_confined_to_document_tree(self):
        sub = self.root / "sub"
        sub.mkdir()
        (self.root / "private.png").write_bytes(b"private")
        (sub / "copy.png").symlink_to(self.root / "private.png")
        (sub / "my file.png").write_bytes(b"ok")
        path = sub / "img.md"
        path.write_text(
            "![a](my%20file.png) ![b](copy.png) ![c](https://example.org/x.png)"
        )
        with redirect_stderr(StringIO()):
            _, body = render_document(path)
        self.assertIn("data:image/png;base64,b2s=", body)
        self.assertEqual(body.count("<img"), 1)
        self.assertNotIn("https:", body)

    def test_cli_protects_existing_files(self):
        self.md.write_text("test")
        self.pdf.write_bytes(b"previous")
        with self.assertRaises(SystemExit):
            self.invoke()
        with self.assertRaises(SystemExit):
            self.invoke("-f", "-o", self.md)
        with self.assertRaises(SystemExit):
            self.invoke(self.md)
        self.assertEqual(self.pdf.read_bytes(), b"previous")
        self.assertEqual(self.md.read_text(), "test")

    def test_failed_render_preserves_pdf(self):
        self.pdf.write_bytes(b"previous")
        self.md.write_text("```mermaid\nnot-a-diagram\n```")
        with self.assertRaises(SystemExit):
            self.invoke("--force")
        self.assertEqual(self.pdf.read_bytes(), b"previous")

    @unittest.skipUnless(shutil.which("pdftotext"), "requires Poppler")
    def test_real_pdf(self):
        self.md.write_text(
            "# First\n\n```mermaid\nflowchart TD\nA[Alpha] --> B[Beta]\n```\n\n## Answers\nhidden"
        )
        other = self.root / "second.md"
        other.write_text(
            "# Second\n\n```mermaid\nsequenceDiagram\nA->>B: Ping\n```\n\n## Answers\nhidden"
        )
        self.invoke(
            other,
            "--merge",
            "--theme",
            "workbook",
            "--before",
            "answers",
            "--paper",
            "letter",
            "-o",
            self.pdf,
        )
        text = subprocess.check_output(["pdftotext", self.pdf, "-"], text=True)
        self.assertNotIn("hidden", text)
        first, second = text.rstrip().split("\f")
        self.assertIn("Alpha", first)
        self.assertIn("Beta", first)
        self.assertIn("Ping", second)
        self.assertNotIn("flowchart TD", first)
        self.assertNotIn("sequenceDiagram", second)
