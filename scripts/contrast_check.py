"""WCAG 2.1 contrast check for MediStory's colour pairs. Run: python scripts/contrast_check.py
Exit code is 1 when any pair fails, so it can run in CI."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WHITE, SLATE50 = (255, 255, 255), (248, 250, 252)

# Tailwind v3 palette values used in the templates
TW = {
    "slate-400": (148, 163, 184), "slate-500": (100, 116, 139), "slate-600": (71, 85, 105),
    "slate-700": (51, 65, 85), "slate-800": (30, 41, 59), "slate-900": (15, 23, 42),
    "red-600": (220, 38, 38), "red-700": (185, 28, 28), "emerald-700": (4, 120, 87),
    "amber-700": (180, 83, 9), "amber-800": (146, 64, 14), "sky-700": (3, 105, 161), "sky-800": (7, 89, 133),
    "amber-50": (255, 251, 235), "red-50": (254, 242, 242), "emerald-50": (236, 253, 245),
    "sky-50": (240, 249, 255), "amber-500": (245, 158, 11), "amber-600": (217, 119, 6),
    "emerald-700": (4, 120, 87), "emerald-800": (6, 95, 70), "amber-700": (180, 83, 9), "amber-800": (146, 64, 14),
}


def lum(rgb):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def theme_vars():
    css = (ROOT / "static/css/theme.css").read_text()
    themes = {}
    for selector, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        name = "user" if ":root" in selector else selector.strip().lstrip(".").replace("theme-", "")
        found = dict(re.findall(r"--accent-(\d+):\s*(\d+) (\d+) (\d+);", body) and
                     {k: (int(r), int(g), int(b)) for k, r, g, b in re.findall(r"--accent-(\d+):\s*(\d+) (\d+) (\d+);", body)})
        if found:
            themes[name] = found
    return themes


def main():
    failures = 0
    rows = []

    def check(label, fg, bg, minimum):
        nonlocal failures
        r = ratio(fg, bg)
        ok = r >= minimum
        failures += not ok
        rows.append((("PASS" if ok else "FAIL"), f"{r:5.2f}", f">={minimum}", label))

    for name, v in theme_vars().items():
        check(f"[{name}] white text on accent-500 button", WHITE, v["500"], 4.5)
        check(f"[{name}] accent-600 text on white", v["600"], WHITE, 4.5)
        check(f"[{name}] accent-600 text on accent-50 tint", v["600"], v["50"], 4.5)
        check(f"[{name}] white text on accent-600 (hover/active)", WHITE, v["600"], 4.5)
        check(f"[{name}] accent-500 UI border/icon on white (non-text 3:1)", v["500"], WHITE, 3.0)

    check("body text slate-800 on slate-50", TW["slate-800"], SLATE50, 4.5)
    check("secondary text slate-600 on white", TW["slate-600"], WHITE, 4.5)
    check("muted text slate-500 on white", TW["slate-500"], WHITE, 4.5)
    check("muted text slate-500 on slate-50", TW["slate-500"], SLATE50, 4.5)
    check("amber-700 on amber-50 (warning badge)", TW["amber-700"], TW["amber-50"], 4.5)
    check("amber-800 on amber-50 (banner)", TW["amber-800"], TW["amber-50"], 4.5)
    check("red-700 on red-50 (error text)", TW["red-700"], TW["red-50"], 4.5)
    check("emerald-700 on emerald-50 (success badge)", TW["emerald-700"], TW["emerald-50"], 4.5)
    check("sky-800 on sky-50 (assist panel)", TW["sky-800"], TW["sky-50"], 4.5)
    check("white on emerald-700 (approve button)", WHITE, TW["emerald-700"], 4.5)
    check("white on amber-700 (secondary button)", WHITE, TW["amber-700"], 4.5)
    check("white on amber-800 (secondary hover)", WHITE, TW["amber-800"], 4.5)
    check("white on red-600 (danger button)", WHITE, TW["red-600"], 4.5)
    check("white on sky-700 (assist button)", WHITE, TW["sky-700"], 4.5)
    check("red-600 text on white (error)", TW["red-600"], WHITE, 4.5)

    for status, ratio_text, need, label in rows:
        print(f"{status}  {ratio_text}  {need:>6}  {label}")
    print(f"\n{failures} failing pair(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
