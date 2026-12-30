import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import Error

from .render import make_pdf


def parser():
    p = argparse.ArgumentParser(
        description="Typeset Markdown as a PDF. No files are uploaded or sent to a printer."
    )
    p.add_argument("files", nargs="*", type=Path, metavar="FILE")
    p.add_argument(
        "-o", "--output", type=Path, help="default: beside the input, or merged.pdf"
    )
    p.add_argument(
        "--merge",
        action="store_true",
        help="combine files in order, each on a new page",
    )
    p.add_argument(
        "--before",
        metavar="HEADING",
        help="stop before the first heading containing this text",
    )
    p.add_argument(
        "--theme", choices=["paper", "technical", "workbook"], default="paper"
    )
    p.add_argument(
        "--paper", type=str.lower, choices=["a4", "letter", "a5", "legal"], default="a4"
    )
    p.add_argument(
        "--margin", type=int, default=15, metavar="MM", help="page margin (12–40 mm)"
    )
    p.add_argument("--font", help="installed body font family")
    p.add_argument(
        "--font-size", type=float, default=10, metavar="PT", help="body size (7–24 pt)"
    )
    p.add_argument(
        "--preview",
        action="store_true",
        help="open the resulting PDF in the default viewer",
    )
    p.add_argument("-f", "--force", action="store_true", help="replace an existing PDF")
    p.add_argument(
        "--install-browser",
        action="store_true",
        help="download the matching Chromium shell and exit",
    )
    return p


def save(pdf: bytes, path: Path, force: bool):
    # Publish only complete documents, even when replacing an existing PDF.
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        tmp = Path(directory) / "output.pdf"
        tmp.touch(mode=0o600)
        tmp.write_bytes(pdf)
        if force:
            tmp.replace(path)
        else:
            os.link(tmp, path)


def main():
    p = parser()
    args = p.parse_args()
    if args.install_browser:
        return subprocess.call(
            [sys.executable, "-m", "playwright", "install", "--only-shell", "chromium"]
        )
    if not args.files:
        p.error("provide a Markdown file")
    if len(args.files) > 1 and not args.merge:
        p.error("use --merge to combine multiple files")
    if not 12 <= args.margin <= 40 or not 7 <= args.font_size <= 24:
        p.error("use a margin of 12–40 mm and a font size of 7–24 pt")
    if args.font and not all(c.isalnum() or c in " -_." for c in args.font):
        p.error("--font expects a single font family name")
    files = [f.expanduser() for f in args.files]
    output = (
        args.output
        or (Path("merged.pdf") if args.merge else files[0].with_suffix(".pdf"))
    ).expanduser()
    if output.suffix.lower() != ".pdf" or output.resolve() in {
        f.resolve() for f in files
    }:
        p.error("choose a separate .pdf output file")
    if output.exists() and not args.force:
        p.error(f"{output} already exists; use --force to replace it")
    try:
        pdf = make_pdf(files, args)
        save(pdf, output, args.force)
        print(output)
        if args.preview:
            if sys.platform == "win32":
                os.startfile(output.resolve())
            else:
                subprocess.run(
                    [
                        "open" if sys.platform == "darwin" else "xdg-open",
                        output.resolve(),
                    ],
                    check=True,
                )
    except (OSError, ValueError, subprocess.CalledProcessError, Error) as exc:
        if "Executable doesn't exist" in str(exc):
            p.exit(
                1, "mdprint: run mdprint --install-browser once to install Chromium\n"
            )
        p.exit(1, f"mdprint: {exc}\n")
