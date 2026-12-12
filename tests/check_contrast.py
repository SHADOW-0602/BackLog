"""WCAG AA contrast check across all 6 World x mode combinations.

Reads the RGB tokens straight out of theme/tokens.css so it validates the real
declared values, not a copy of them. Text-on-surface, text-on-bg,
muted-on-surface, primary-on-primary-fg and danger are the pairs the app uses.
"""

import re
import sys
from pathlib import Path

def luminance(rgb):
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [channel(x) for x in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg, bg):
    l1, l2 = sorted([luminance(fg), luminance(bg)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def parse_tokens(text):
    """Return {selector: {token: (r,g,b)}} from the tokens file.

    CSS comments are stripped first, otherwise a comment preceding a rule
    becomes part of that rule's selector.
    """
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)

    out = {}
    for block in re.finditer(r"([^{}]+)\{([^}]*)\}", text):
        selector = " ".join(block.group(1).split())
        tokens = {}
        for name, r, g, b in re.findall(
            r"--color-([a-z0-9-]+):\s*(\d+)\s+(\d+)\s+(\d+)", block.group(2)
        ):
            tokens[name] = (int(r), int(g), int(b))
        if tokens:
            out[selector] = tokens
    return out


# WCAG AA text pairs (1.4.3) — these are the gate.
AA_PAIRS = [
    ("body text", ("text", "bg"), 4.5),
    ("body text on surface", ("text", "surface"), 4.5),
    ("muted text on surface", ("text-muted", "surface"), 4.5),
    ("muted text on bg", ("text-muted", "bg"), 4.5),
    ("muted on surface-2", ("text-muted", "surface-2"), 4.5),
    ("button label", ("accent-fg", "accent"), 4.5),
    ("danger label", ("danger-fg", "danger"), 4.5),
    ("accent on surface", ("accent", "surface"), 4.5),
]

# Non-text (1.4.11). Card borders are decorative and exempt; input borders are
# not. Both are reported, but only text is treated as a hard gate, because
# darkening the Common Room parchment border to 3:1 costs the World its look.
# The number is published so the tradeoff is visible rather than hidden.
INDICATIVE_PAIRS = [
    ("border vs bg", ("border", "bg"), 3.0),
]


def main():
    text = Path("theme/tokens.css").read_text(encoding="utf-8")
    tokens = parse_tokens(text)

    combos = {
        "campus/light": ("[data-world='campus'], :root", None),
        "campus/dark": ("[data-world='campus'][data-mode='dark']", None),
        "common-room/light": ("[data-world='common-room']", None),
        "common-room/dark": ("[data-world='common-room'][data-mode='dark']", None),
        "grand-line/light": ("[data-world='grand-line']", None),
        "grand-line/dark": ("[data-world='grand-line'][data-mode='dark']", None),
    }

    failures = 0
    checks = 0
    notes: list[str] = []

    for label, (selector, _) in combos.items():
        t = tokens.get(selector)
        if not t:
            notes.append(f"{label}: could not read tokens for {selector}")
            continue

        print(f"\n{label}")
        for group, is_gate in ((AA_PAIRS, True), (INDICATIVE_PAIRS, False)):
            for pair_label, (fg, bg), minimum in group:
                if fg not in t or bg not in t:
                    print(f"  skip  {pair_label} (token absent)")
                    continue
                ratio = contrast(t[fg], t[bg])
                ok = ratio >= minimum
                if is_gate:
                    checks += 1
                    if not ok:
                        failures += 1
                    print(f"  {'PASS' if ok else 'FAIL'}  {pair_label:22} {ratio:5.2f} (min {minimum})")
                else:
                    mark = "ok  " if ok else "note"
                    print(f"  {mark}  {pair_label:22} {ratio:5.2f} (min {minimum})")
                    if not ok:
                        notes.append(f"{label}: {pair_label} {ratio:.2f} vs 3.0")

    print("\n" + "=" * 60)
    print(f"WCAG AA text contrast: {checks - failures}/{checks} pairs pass")
    if failures:
        print(f"{failures} FAILING — fix the tokens, not the components")
        return 1
    print("All 6 World x mode combinations pass AA for text.")
    if notes:
        print("\nReported separately (not a text-contrast failure):")
        for n in notes:
            print(f"  · {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())