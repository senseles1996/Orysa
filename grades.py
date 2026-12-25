"""ASC CDL grades for Orysa video, applied to sRGB code values."""

from __future__ import annotations

LUMA = (0.2126, 0.7152, 0.0722)

# slope, offset і power — по каналах R, G, B. sat — після них.
GRADES: dict[str, dict] = {
    "dawn": {
        "slope": (1.06, 1.00, 0.90),
        "offset": (0.03, 0.015, 0.0),
        "power": (0.96, 0.98, 1.02),
        "sat": 1.12,
    },
    "plum": {
        "slope": (1.04, 0.92, 1.08),
        "offset": (0.01, 0.0, 0.02),
        "power": (1.0, 1.02, 0.96),
        "sat": 1.05,
    },
    "warm": {
        "slope": (1.12, 1.02, 0.86),
        "offset": (0.02, 0.01, 0.0),
        "power": (0.98, 1.0, 1.04),
        "sat": 1.08,
    },
    "mono": {
        "slope": (1.08, 1.08, 1.08),
        "offset": (-0.04, -0.04, -0.04),
        "power": (1.0, 1.0, 1.0),
        "sat": 0.0,
    },
    "soft": {
        "slope": (0.92, 0.92, 0.94),
        "offset": (0.05, 0.05, 0.04),
        "power": (0.95, 0.95, 0.96),
        "sat": 0.88,
    },
    "vivid": {
        "slope": (1.06, 1.06, 1.04),
        "offset": (0.0, 0.0, 0.0),
        "power": (0.98, 0.98, 0.98),
        "sat": 1.45,
    },
    "fade": {
        "slope": (0.82, 0.84, 0.86),
        "offset": (0.08, 0.07, 0.06),
        "power": (1.0, 1.0, 1.0),
        "sat": 0.75,
    },
    "night": {
        "slope": (0.78, 0.84, 1.08),
        "offset": (0.0, 0.0, 0.02),
        "power": (1.08, 1.05, 0.98),
        "sat": 1.05,
    },
}


def _clamp(value: float) -> float:
    return 0.0 if value < 0 else 1.0 if value > 1 else value


def grade_rgb(rgb: tuple[float, float, float], name: str) -> tuple[float, float, float]:
    """Повертає новий колір 0…1. Невідома назва лишає кадр як є."""
    spec = GRADES.get(name)
    if spec is None:
        return rgb
    curved = []
    for channel, slope, offset, power in zip(
            rgb, spec["slope"], spec["offset"], spec["power"]):
        lifted = _clamp(channel * slope + offset)
        curved.append(_clamp(lifted ** power))
    red, green, blue = curved
    luma = LUMA[0] * red + LUMA[1] * green + LUMA[2] * blue
    sat = spec["sat"]
    return tuple(_clamp(luma + sat * (channel - luma))
                 for channel in (red, green, blue))


def _num(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def grade_svg() -> str:
    """Прихований SVG: ті самі кроки, що grade_rgb, для CSS і полотна."""
    filters = []
    for name, spec in GRADES.items():
        linear = []
        gamma = []
        for channel, slope, offset, power in zip(
                "RGB", spec["slope"], spec["offset"], spec["power"]):
            linear.append(
                f'<feFunc{channel} type="linear" slope="{_num(slope)}" '
                f'intercept="{_num(offset)}"/>')
            gamma.append(
                f'<feFunc{channel} type="gamma" amplitude="1" '
                f'exponent="{_num(power)}" offset="0"/>')
        filters.append(
            f'<filter id="grade-{name}" color-interpolation-filters="sRGB" '
            f'x="0" y="0" width="100%" height="100%">'
            f'<feComponentTransfer>{"".join(linear)}</feComponentTransfer>'
            f'<feComponentTransfer>{"".join(gamma)}</feComponentTransfer>'
            f'<feColorMatrix type="saturate" values="{_num(spec["sat"])}"/>'
            f'</filter>')
    return ('<svg class="grade-defs" aria-hidden="true" focusable="false">'
            + "".join(filters) + "</svg>")
