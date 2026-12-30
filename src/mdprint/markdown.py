import base64
import mimetypes
import re
import sys
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound


def image_data(src: str, root: Path) -> str:
    url = urlsplit(src)
    path = (root / unquote(url.path)).resolve()
    mime = mimetypes.guess_type(path.name)[0]
    if (
        url.scheme
        or url.netloc
        or not path.is_relative_to(root)
        or not mime
        or not mime.startswith("image/")
        or not path.is_file()
    ):
        raise ValueError("not a local image inside the document directory")
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def fence(tokens, idx, options, env):
    token = tokens[idx]
    lang = token.info.strip().split(maxsplit=1)[0].lower() if token.info.strip() else ""
    if lang == "mermaid":
        return f'<figure class="mermaid">{escape(token.content)}</figure>\n'
    try:
        lexer = get_lexer_by_name(lang or "text", stripnl=False, ensurenl=False)
        body = highlight(token.content, lexer, HtmlFormatter(nowrap=True))
    except ClassNotFound:
        body = escape(token.content)
    return f'<pre class="highlight"><code>{body.rstrip(chr(10))}</code></pre>\n'


def heading_text(token):
    return "".join(t.content for t in token.children)


def render_document(path: Path, before: str | None = None) -> tuple[str, str]:
    md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    md.renderer.rules["fence"] = fence
    root = path.parent.resolve()
    source = path.read_text(encoding="utf-8-sig")
    tokens = md.parse(source)
    if before is not None:
        for i, token in enumerate(tokens):
            if (
                token.type == "heading_open"
                and token.level == 0
                and before.casefold() in heading_text(tokens[i + 1]).casefold()
            ):
                tokens = tokens[:i]
                break
        else:
            raise ValueError(f"{path.name}: heading containing {before!r} not found")
    if not tokens:
        raise ValueError(f"{path.name}: no content to print")
    title = None
    for i, token in enumerate(tokens):
        if token.type != "inline":
            continue
        if not title and i and tokens[i - 1].type == "heading_open":
            title = heading_text(token)
        if i >= 2 and tokens[i - 2].type == "list_item_open" and token.children:
            first = token.children[0]
            match = re.match(r"^\[([ xX])\]\s+", first.content)
            if first.type == "text" and match:
                tokens[i - 2].attrSet(
                    "class", "task done" if match[1].lower() == "x" else "task"
                )
                first.content = first.content[match.end() :]
        for child in token.children:
            if child.type == "image":
                src = child.attrGet("src")
                try:
                    child.attrSet("src", image_data(src, root))
                except (OSError, ValueError) as exc:
                    print(
                        f"mdprint: {path.name}: skipped image {src!r}: {exc}",
                        file=sys.stderr,
                    )
                    child.type = "text"
                    child.content = f"[Image: {child.content or 'unavailable'}]"
    html = md.renderer.render(tokens, md.options, {})
    return title or path.stem, f"<article>{html}</article>"
