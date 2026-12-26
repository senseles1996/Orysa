"""SS27 styling maps to existing, recolourable Orysa entitlements."""
from html import escape
import json
from pathlib import Path

SLOTS = ("top", "bottoms", "shoes")
LOOKS = (
    ("Never Basic", "oversized", ("sweater", "cargo", "shoes"), "#22252a", "#6b7280"),
    ("After Hours", "relaxed", ("hoodie", "cargo", "boots"), "#8a8f98", "#22252a"),
    ("Raw Edge", "oversized", ("blazer", "cargo", "platform"), "#22252a", "#22252a"),
    ("City Drift", "relaxed", ("jacket", "cargo", "boots"), "#8a8f98", "#6b7280"),
    ("Soft Focus", "draped", ("sweater", "skirt", "platform"), "#22252a", "#6b7280"),
    ("Off Grid", "boxy", ("jacket", "shorts", "shoes"), "#22252a", "#22252a"),
)
SETS = [tuple(zip(SLOTS, row[2])) for row in LOOKS]
PIECES = {piece for look in SETS for piece in look}


def styles_for(field, value):
    return [i for i, look in enumerate(SETS, 1) if (field, value) in look]


def look_for(value, number):
    """Only a look which contains the given piece may supply its colour."""
    return next((i for i, row in enumerate(LOOKS, 1)
                 if str(i) == str(number) and value in row[2]), None)


def outfit(index):
    _, _, values, top, bottom = LOOKS[index]
    return dict(zip(SLOTS, values), top_color=top, bottom_color=bottom, shoe_color="#22252a")


def price_cart(values, prices):
    """Apply 10% only for complete disjoint trios. Never trust client prices."""
    if not isinstance(values, list) or not 1 <= len(values) <= len(PIECES):
        raise ValueError
    by_key = {value: (field, value) for field, value in PIECES}
    if any(not isinstance(key, str) or key not in by_key for key in values):
        raise ValueError
    items = {by_key[key] for key in values}
    if len(items) != len(values):
        raise ValueError
    total = sum(prices[value] for field, value in items)
    # A single cargo entitlement participates in four looks. Do not let
    # catalogue order choose a smaller discount or discount it twice.
    bundles = [(set(look), sum(prices[v] for _, v in look) // 10)
               for look in SETS if items.issuperset(look)]

    def saving(remaining, start):
        return max((amount + saving(remaining - trio, i + 1)
                    for i, (trio, amount) in enumerate(bundles)
                    if i >= start and trio <= remaining), default=0)

    return items, total - saving(items, 0)


def page(viewer, owned, balance, prices, lang, version, brand):
    data = dict(looks=[dict(name=name, fit=fit, items=values)
                       for name, fit, values, *_ in LOOKS],
                prices=prices, owned=[v for f, v in owned & PIECES],
                balance=balance, uid=viewer["id"] if viewer else 0,
                canPurchase=bool(viewer and viewer["age_band"] == "18+" and not viewer["is_ai"]),
                csrf=viewer["csrf_token"] if viewer else "", version=version)
    template = Path(__file__).with_name("static").joinpath("runway.html").read_text("utf-8")
    return (template.replace("@LANG@", "uk" if lang == "uk" else "en")
            .replace("@VERSION@", version).replace("@BRAND@", escape(brand))
            .replace("@DATA@", escape(json.dumps(data))))
