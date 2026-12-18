#!/usr/bin/env python3
"""OKLCH helpers for palettes and gradients, standard library only.

React Native does not parse oklch() colors, so tokens are designed in OKLCH and
shipped as hex. Usage:
  python oklch.py hex "#E8792B"                  # hex -> oklch(L C H)
  python oklch.py ramp "#E8792B" [--steps 9]     # tints with the base hue, even lightness steps
  python oklch.py gradient "#E8792B" "#2B6BE8" [--stops 7]   # stops interpolated in OKLCH
Colors outside sRGB keep L and H and lose chroma until they fit.
"""
import argparse
import math
import sys


def _parse_hex(value: str) -> tuple[float, float, float]:
    digits = value.strip().lstrip("#")
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    if len(digits) != 6:
        raise ValueError(f"invalid hex color: {value}")
    return tuple(int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _to_gamma(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def hex_to_oklch(value: str) -> tuple[float, float, float]:
    r, g, b = (_to_linear(c) for c in _parse_hex(value))
    l = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    big_l = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    chroma = math.hypot(a, bb)
    hue = math.degrees(math.atan2(bb, a)) % 360 if chroma > 1e-6 else 0.0
    return big_l, chroma, hue


def _oklch_to_linear_rgb(big_l: float, chroma: float, hue: float) -> tuple[float, float, float]:
    a = chroma * math.cos(math.radians(hue))
    b = chroma * math.sin(math.radians(hue))
    l = (big_l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (big_l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (big_l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def _in_gamut(rgb: tuple[float, float, float]) -> bool:
    return all(-1e-4 <= c <= 1 + 1e-4 for c in rgb)


def oklch_to_hex(big_l: float, chroma: float, hue: float) -> str:
    big_l = min(max(big_l, 0.0), 1.0)
    rgb = _oklch_to_linear_rgb(big_l, chroma, hue)
    if not _in_gamut(rgb):
        low, high = 0.0, chroma
        for _ in range(30):
            mid = (low + high) / 2
            if _in_gamut(_oklch_to_linear_rgb(big_l, mid, hue)):
                low = mid
            else:
                high = mid
        rgb = _oklch_to_linear_rgb(big_l, low, hue)
    channels = (round(min(max(_to_gamma(min(max(c, 0.0), 1.0)), 0.0), 1.0) * 255) for c in rgb)
    return "#" + "".join(f"{c:02X}" for c in channels)


def ramp(base: str, steps: int) -> list[str]:
    _, chroma, hue = hex_to_oklch(base)
    top, bottom = 0.97, 0.25
    return [oklch_to_hex(top - (top - bottom) * i / (steps - 1), chroma, hue) for i in range(steps)]


def gradient(start: str, end: str, stops: int) -> list[str]:
    l1, c1, h1 = hex_to_oklch(start)
    l2, c2, h2 = hex_to_oklch(end)
    if c1 < 1e-6:
        h1 = h2
    if c2 < 1e-6:
        h2 = h1
    delta = ((h2 - h1 + 180) % 360) - 180
    out = []
    for i in range(stops):
        t = i / (stops - 1)
        out.append(oklch_to_hex(l1 + (l2 - l1) * t, c1 + (c2 - c1) * t, (h1 + delta * t) % 360))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_hex = sub.add_parser("hex")
    p_hex.add_argument("color")
    p_ramp = sub.add_parser("ramp")
    p_ramp.add_argument("color")
    p_ramp.add_argument("--steps", type=int, default=9)
    p_grad = sub.add_parser("gradient")
    p_grad.add_argument("start")
    p_grad.add_argument("end")
    p_grad.add_argument("--stops", type=int, default=7)
    args = parser.parse_args()
    try:
        if args.cmd == "hex":
            big_l, chroma, hue = hex_to_oklch(args.color)
            print(f"oklch({big_l:.3f} {chroma:.3f} {hue:.1f})")
        elif args.cmd == "ramp":
            if args.steps < 2:
                raise ValueError("--steps must be at least 2")
            print("\n".join(ramp(args.color, args.steps)))
        else:
            if args.stops < 2:
                raise ValueError("--stops must be at least 2")
            print("\n".join(gradient(args.start, args.end, args.stops)))
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
