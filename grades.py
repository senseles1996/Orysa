"""Колір відео Orysa у просторі Rec. 709.

Первинні кольори Rec. 709 і sRGB однакові (D65), тому матриці між ними немає.
Відрізняється лише крива. Піксель на сторінці вже sRGB, тож його розкодовуємо
кривою sRGB у лінійне світло з тими самими первинними. Там працює CDL і
яскравість Y = 0.2126 R + 0.7152 G + 0.0722 B. Крива Rec. 709 лишається для
коду відео до показу: на екрані її не накладаємо вдруге.
"""

from __future__ import annotations

# Яскравість лінійного RGB, ITU-R BT.709.
LUMA = (0.2126, 0.7152, 0.0722)

# slope, offset і power — у лінійному світлі, по каналах R, G, B.
GRADES: dict[str, dict] = {
    "dawn": {
        "slope": (1.08, 1.02, 0.92),
        "offset": (0.004, 0.002, 0.0),
        "power": (0.98, 1.0, 1.02),
        "sat": 1.15,
    },
    "plum": {
        "slope": (1.06, 0.94, 1.10),
        "offset": (0.002, 0.0, 0.003),
        "power": (1.0, 1.02, 0.98),
        "sat": 1.08,
    },
    "warm": {
        "slope": (1.14, 1.04, 0.88),
        "offset": (0.003, 0.001, 0.0),
        "power": (0.98, 1.0, 1.03),
        "sat": 1.10,
    },
    "mono": {
        "slope": (1.05, 1.05, 1.05),
        "offset": (0.0, 0.0, 0.0),
        "power": (1.0, 1.0, 1.0),
        "sat": 0.0,
    },
    "soft": {
        "slope": (0.94, 0.94, 0.96),
        "offset": (0.006, 0.006, 0.005),
        "power": (0.97, 0.97, 0.98),
        "sat": 0.90,
    },
    "vivid": {
        "slope": (1.04, 1.04, 1.02),
        "offset": (0.0, 0.0, 0.0),
        "power": (0.99, 0.99, 0.99),
        "sat": 1.45,
    },
    "fade": {
        "slope": (0.88, 0.90, 0.92),
        "offset": (0.005, 0.004, 0.003),
        "power": (1.0, 1.0, 1.0),
        "sat": 0.78,
    },
    "night": {
        "slope": (0.82, 0.90, 1.16),
        "offset": (0.0, 0.0, 0.004),
        "power": (1.04, 1.02, 0.98),
        "sat": 1.08,
    },
}


def _clamp(value: float) -> float:
    return 0.0 if value < 0 else 1.0 if value > 1 else value


def srgb_to_linear(code: float) -> float:
    """Зворотна крива sRGB. Для пікселя, який уже на екрані."""
    code = _clamp(code)
    if code <= 0.04045:
        return code / 12.92
    return ((code + 0.055) / 1.055) ** 2.4


def linear_to_srgb(light: float) -> float:
    light = _clamp(light)
    if light <= 0.0031308:
        return 12.92 * light
    return 1.055 * (light ** (1 / 2.4)) - 0.055


def linear_to_rec709(light: float) -> float:
    """OETF Rec. 709: лінійне світло сцени → код відео. Не для пікселя CSS."""
    light = _clamp(light)
    if light < 0.018:
        return 4.5 * light
    return 1.099 * (light ** 0.45) - 0.099


def rec709_to_linear(code: float) -> float:
    """Зворотна OETF Rec. 709. Поріг коду 0.081 = 4.5 × 0.018."""
    code = _clamp(code)
    if code < 0.081:
        return code / 4.5
    return ((code + 0.099) / 1.099) ** (1 / 0.45)


def grade_rgb(rgb: tuple[float, float, float], name: str) -> tuple[float, float, float]:
    """sRGB код на вході й виході. Невідома назва кадр не змінює."""
    spec = GRADES.get(name)
    if spec is None:
        return rgb
    linear = [srgb_to_linear(channel) for channel in rgb]
    curved = []
    for channel, slope, offset, power in zip(
            linear, spec["slope"], spec["offset"], spec["power"]):
        lifted = _clamp(channel * slope + offset)
        curved.append(_clamp(lifted ** power))
    red, green, blue = curved
    luma = LUMA[0] * red + LUMA[1] * green + LUMA[2] * blue
    sat = spec["sat"]
    graded = tuple(_clamp(luma + sat * (channel - luma))
                   for channel in (red, green, blue))
    return tuple(linear_to_srgb(channel) for channel in graded)


def _num(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def grade_svg() -> str:
    """Ті самі кроки в лінійному світлі: браузер сам робить криву sRGB."""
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
            f'<filter id="grade-{name}" color-interpolation-filters="linearRGB" '
            f'x="0" y="0" width="100%" height="100%">'
            f'<feComponentTransfer>{"".join(linear)}</feComponentTransfer>'
            f'<feComponentTransfer>{"".join(gamma)}</feComponentTransfer>'
            f'<feColorMatrix type="saturate" values="{_num(spec["sat"])}"/>'
            f'</filter>')
    return ('<svg class="grade-defs" aria-hidden="true" focusable="false">'
            + "".join(filters) + "</svg>")


# Первинні xy. Синій Rec. 709 і DCI-P3 збігається: 0.15, 0.06.
REC709_PRIMARIES = {"r": (0.64, 0.33), "g": (0.30, 0.60), "b": (0.15, 0.06)}
DISPLAY_P3_PRIMARIES = {"r": (0.680, 0.320), "g": (0.265, 0.690), "b": (0.150, 0.060)}
D65 = (0.3127, 0.3290)
# Кінотеатр DCI-P3: та сама гама, але біла не D65 і гама 2.6. Для телефону це не те.
DCI_WHITE = (0.314, 0.351)
DCI_GAMMA = 2.6


def _xy_y(x: float, y: float) -> tuple[float, float, float]:
    return (x / y, 1.0, (1.0 - x - y) / y)


def _mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)]


def _invert(m: list[list[float]]) -> list[list[float]]:
    a, b, c = m[0]
    d, e, f = m[1]
    g, h, i = m[2]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return [
        [(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
        [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
        [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det],
    ]


def _apply(m: list[list[float]], rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    return tuple(sum(m[row][col] * rgb[col] for col in range(3)) for row in range(3))


def _rgb_to_xyz(primaries: dict, white: tuple[float, float]) -> list[list[float]]:
    columns = [_xy_y(*primaries[name]) for name in ("r", "g", "b")]
    raw = [[columns[col][row] for col in range(3)] for row in range(3)]
    scale = _apply(_invert(raw), _xy_y(*white))
    return [[raw[row][col] * scale[col] for col in range(3)] for row in range(3)]


def _to_rec709(primaries: dict) -> list[list[float]]:
    source = _rgb_to_xyz(primaries, D65)
    rec709 = _rgb_to_xyz(REC709_PRIMARIES, D65)
    return _mul(_invert(rec709), source)


DISPLAY_P3_TO_REC709 = _to_rec709(DISPLAY_P3_PRIMARIES)


def display_p3_to_rec709(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """Лінійний Display P3 → лінійний Rec. 709. Канал може вийти за 0…1."""
    return _apply(DISPLAY_P3_TO_REC709, rgb)


def gamut_area(primaries: dict) -> float:
    red, green, blue = (primaries[name] for name in ("r", "g", "b"))
    return abs(
        red[0] * (green[1] - blue[1])
        + green[0] * (blue[1] - red[1])
        + blue[0] * (red[1] - green[1])) / 2

