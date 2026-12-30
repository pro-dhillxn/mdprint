# mdprint

Turn UTF-8 Markdown into a local, paginated PDF. Nothing is sent to a printer.
After installing the dependencies and browser, rendering works offline.

## Install

From this directory, with [uv](https://docs.astral.sh/uv/) installed:

```sh
uv tool install .
mdprint --install-browser  # once, unless the matching Playwright Chromium shell is cached
```

Requires Python 3.11+ and a system capable of running sandboxed Chromium as a
regular user. Use `uv tool install --reinstall .` after changing the project.

## Print

```sh
mdprint notes.md                    # creates notes.pdf beside notes.md
mdprint notes.md -f --preview       # replace PDF, open it in your viewer
mdprint manual.md --theme technical --paper letter -o print.pdf
mdprint chapter*.md --merge -o book.pdf
mdprint lesson.md --before Debrief --theme workbook -o handout.pdf
mdprint draft.md --font "Noto Serif" --font-size 11 --margin 18
```

- **paper** (default): serif body and monochrome code. **technical**: sans serif,
  blue accents and syntax colours. **workbook**: roomier text with ruled notes
  after each document.
- Default layout: A4, 10 pt body, 15 mm margins. Also supports A5, Letter and Legal.
  Choose installed fonts; missing families fall back to system fonts.
- `--merge` prints inputs in argument order, each starting a new page. Defaults to
  `merged.pdf` in the working directory. Existing files need `--force`.
- `--before TEXT` excludes the first unquoted, top-level Markdown heading containing
  TEXT (case-insensitive) and everything after it. If *any* input lacks the heading,
  no output is written. This is a section cutoff, not a redaction tool.
- `--preview` opens the finished PDF with the system viewer. Use its print dialog
  to select your printer. See `mdprint --help` for all options.

## Markdown

CommonMark plus pipe tables, strikethrough, task lists, Pygments code fences
and fenced `mermaid` diagrams. Raw HTML prints as text. Images must be local files
inside each document's directory tree. Missing, remote or out-of-tree images
produce a warning and a placeholder. Review the PDF before sharing: it can include
linked local images, and very wide tables or dense diagrams may need a larger sheet.

## Development

```sh
uv sync
uv run mdprint --install-browser
uv run python -m unittest discover -s tests -v
```

The end-to-end text check uses Poppler's `pdftotext` when available.
Mermaid 11.17.2 is bundled from the npm package (`dist/mermaid.min.js`,
MIT; see `src/mdprint/vendor/MERMAID-LICENSE`). No CDN or Node.js installation
is needed at runtime.
