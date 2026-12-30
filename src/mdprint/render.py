import json
import secrets
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright
from pygments.formatters import HtmlFormatter

from .markdown import render_document

HERE = Path(__file__).parent
PAPER = {
    "a4": (210, 297),
    "a5": (148, 210),
    "letter": (215.9, 279.4),
    "legal": (215.9, 355.6),
}


def stylesheet(title, args):
    width, height = PAPER[args.paper]
    w, h = width - 2 * args.margin, height - 2 * args.margin
    label = " ".join(title.split())
    if len(label) > w / 2:
        label = label[: int(w / 2) - 1] + "…"
    label = json.dumps(label, ensure_ascii=False).replace("<", r"\3c ")
    font = f'--body: "{args.font}", sans-serif;' if args.font else ""
    style = "friendly" if args.theme == "technical" else "bw"
    return (
        (HERE / "print.css").read_text()
        + HtmlFormatter(style=style).get_style_defs(".highlight")
        + f"""
        @page {{
            size: {args.paper};
            margin: {args.margin}mm;
            @bottom-left {{ content: {label}; }}
        }}
        body.{args.theme} {{
            {font}
            font-size: {args.font_size}pt;
            width: {w}mm;
            --max-height: {h * 0.86}mm;
        }}
        """
    )


def make_pdf(files, args):
    documents = [render_document(path, args.before) for path in files]
    title = (
        documents[0][0] if len(files) == 1 else (args.output or Path("merged.pdf")).stem
    )
    css = stylesheet(title, args)
    body = "".join(html for _, html in documents)
    nonce = secrets.token_hex(16)
    html = f"""<!doctype html><html><head><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy"
        content="default-src 'none'; script-src 'nonce-{nonce}'; img-src data:; style-src 'unsafe-inline'">
    <title>{escape(title)}</title><style>{css}</style></head>
    <body class="{args.theme}">{body}</body></html>"""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(chromium_sandbox=True)
        page = browser.new_page(offline=True, service_workers="block")
        page.emulate_media(media="print")
        page.set_content(html)
        if page.locator("figure.mermaid").count():
            page.evaluate(
                """([source, nonce]) => {
                const script = document.createElement("script");
                script.nonce = nonce;
                script.textContent = source;
                document.head.append(script);
            }""",
                [(HERE / "vendor/mermaid.min.js").read_text(), nonce],
            )
            error = page.evaluate((HERE / "diagrams.js").read_text())
            if error:
                raise ValueError(error)
        page.evaluate("document.fonts.ready")
        pdf = page.pdf(
            prefer_css_page_size=True, print_background=True, tagged=True, outline=True
        )
        browser.close()
    return pdf
