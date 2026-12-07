"""colors.py - accent color choices and the colors derived from one accent (no Qt needed)."""

import re

DEFAULT_ACCENT = "#f4a7b9"      # Blush (pastel pink)

ACCENT_CATEGORIES = {
    "Pastel": (("Blush", "#f4a7b9"), ("Peach", "#f9c49a"), ("Butter", "#f3e08a"),
               ("Mint", "#a8dcc0"), ("Sky", "#a9cdf2"), ("Lavender", "#c9b6ee")),
    "Rainbow": (("Red", "#e5484d"), ("Orange", "#f5882b"), ("Yellow", "#f0c419"),
                ("Green", "#3fb56b"), ("Blue", "#3b82f6"), ("Violet", "#8b5cf6")),
    "Bright": (("Hot pink", "#ff4fa3"), ("Tangerine", "#ff7a00"), ("Lime", "#7ed321"),
               ("Aqua", "#00c2d1"), ("Electric blue", "#1e6bff"), ("Purple", "#a020f0")),
    "Monochrome": (("Ink", "#2b2b2b"), ("Graphite", "#555555"), ("Slate", "#808080"),
                   ("Silver", "#a6a6a6"), ("Fog", "#c8c8c8")),
}

_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def is_valid_hex(value):
    return isinstance(value, str) and bool(_HEX.fullmatch(value))


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c))) for c in rgb)


def mix(first, second, amount):
    """Blend two colors: amount 0 = first, 1 = second."""
    a, b = _rgb(first), _rgb(second)
    return _hex(tuple(x * (1 - amount) + y * amount for x, y in zip(a, b)))


def luminance(color):
    r, g, b = _rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def category_of(accent):
    """Name of the category an accent belongs to, or None for a custom color."""
    for name, choices in ACCENT_CATEGORIES.items():
        if any(hex_.lower() == accent.lower() for _, hex_ in choices):
            return name
    return None


def make_theme(accent):
    """Every color the interface needs, all derived from one accent color."""
    text = mix(accent, "#000000", 0.74)
    return {
        "accent": accent,
        "soft": mix(accent, "#ffffff", 0.82),      # field and button fill
        "pill": mix(accent, "#ffffff", 0.62),      # pills, hover
        "line": mix(accent, "#000000", 0.55),      # outlines
        "text": text,
        "muted": mix(text, "#ffffff", 0.45),
        "bg": mix(accent, "#ffffff", 0.94),        # window background
        "bar": mix(accent, "#ffffff", 0.88),       # title bar and tab bar
        "on_accent": "#ffffff" if luminance(accent) < 0.55 else text,
    }
