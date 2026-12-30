"""Static accessibility lint for Django templates (a fast first pass, NOT a replacement for axe / NVDA).
Run: python scripts/a11y_lint.py     Exit code 1 when problems are found."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "templates"
BAD_TEXT = re.compile(r"\btext-(slate|gray|zinc)-(300|400)\b|\btext-white/\d+\b|\bplaceholder-slate-400\b")
BAD_SOLID = re.compile(r"\bbg-(red|sky|emerald|amber|green|blue)-(400|500|600)\b[^\"']*\btext-white\b|\btext-white\b[^\"']*\bbg-(red|sky|amber|green|blue)-(400|500)\b")
TAG = re.compile(r"<(img|button|a|input|select|textarea|video|svg|html|iframe)\b([^>]*)>", re.S | re.I)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def main():
    problems = []
    for f in sorted(ROOT.rglob("*.html")):
        text = f.read_text()
        rel = f.relative_to(ROOT)

        def add(pos, msg):
            problems.append(f"{rel}:{line_of(text, pos)}  {msg}")

        for m in BAD_TEXT.finditer(text):
            add(m.start(), f"low-contrast text utility '{m.group(0)}'")
        for m in BAD_SOLID.finditer(text):
            add(m.start(), "white text on a mid-tone background that fails 4.5:1")
        for m in re.finditer(r'tabindex="([1-9]\d*)"', text):
            add(m.start(), "positive tabindex breaks natural focus order")
        for m in re.finditer(r"<(div|span)\b[^>]*@click=", text):
            if "role=" not in m.group(0) and "tabindex" not in m.group(0) and "button" not in m.group(0):
                add(m.start(), "click handler on a non-interactive element (use <button>)")
        for m in re.finditer(r"<(h[1-6])\b", text):
            pass
        for m in TAG.finditer(text):
            tag, attrs = m.group(1).lower(), m.group(2)
            if tag == "img" and "alt=" not in attrs:
                add(m.start(), "<img> without alt")
            if tag == "html" and "lang=" not in attrs:
                add(m.start(), "<html> without lang")
            if tag == "video" and "aria-label" not in attrs:
                add(m.start(), "<video> without aria-label")
            if tag == "input" and 'type="hidden"' not in attrs and 'type="submit"' not in attrs:
                has_label = "aria-label" in attrs or "id=" in attrs
                if not has_label:
                    add(m.start(), "<input> without id/aria-label (cannot be labelled)")
            if tag in ("input", "select", "textarea") and "id=" in attrs and 'type="hidden"' not in attrs:
                ident = re.search(r'id="([^"{}]+)"', attrs)
                if ident and f'for="{ident.group(1)}"' not in text and "aria-label" not in attrs:
                    add(m.start(), f"form control #{ident.group(1)} has no <label for>")
        # buttons / links that contain only an icon and no text or aria-label
        for m in re.finditer(r"<(button|a)\b([^>]*)>(.*?)</\1>", text, re.S | re.I):
            attrs, inner = m.group(2), m.group(3)
            visible = re.sub(r"{%.*?%}|<[^>]+>", "", inner).strip()
            has_icon_only = ("icon" in inner or "<svg" in inner) and not visible
            if has_icon_only and "aria-label" not in attrs and "title=" not in attrs and "sr-only" not in inner:
                add(m.start(), f"<{m.group(1)}> contains only an icon and has no accessible name")
        if rel.name != "base.html" and "extends" not in text and "<html" in text and "<main" not in text and "id=\"main\"" not in text:
            add(0, "page has no <main> landmark / skip target")

    for p in problems:
        print(p)
    print(f"\n{len(problems)} problem(s) found in {sum(1 for _ in ROOT.rglob('*.html'))} templates.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
