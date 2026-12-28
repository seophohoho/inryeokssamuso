from park_ray import RAMPS

EVERYWHERE = "^(park_|wall_city_window_|wall_cafe_window_)"
FROST = ("#33475a", "#4d657a", "#7890a3", "#a5b8c5", "#cfdbe1", "#eaf0f1", "#fbfdfc")
ORANGE = ("#4a2320", "#6e2f22", "#9a4526", "#c4632c", "#e08a3a", "#f0b356", "#f9d98a")
SCARLET = ("#4d1f22", "#742a27", "#a03a2b", "#c85535", "#e27c46", "#f0a662", "#f9cf95")
YELLOW = ("#5a4524", "#7d602b", "#a48335", "#c5a443", "#dcc05a", "#ebd67d", "#f7ecae")
BROWN = ("#3b302c", "#544338", "#715b48", "#8d7459", "#a88e6d", "#c2aa87", "#dac8a8")
STRAW = ("#5a4c38", "#786749", "#99855f", "#b7a47b", "#d3c49d")
HEDGE = ("#28352f", "#374a3b", "#4a6047", "#627857", "#80926c", "#a3b089", "#c5cda9")
LEAF = RAMPS["leaf"]
HIDDEN = None

SPRING_FLOWERS = "^park_bloom_(tulip|canola|petal)_"
FLOWERS = "^park_bloom_"
PADS = "^park_pads_"
IRISES = "^park_irises_"
ROOFS = "^park_(roof$|office$|gate_r$|wall_)"
MAPLES = "^park_maple_"
HEDGES = "^park_hedge_"
LEAVES = "^park_.*_leaves$"
TWIGS = "^park_.*_twigs$"

LOOKS = {
    "summer": (
        (EVERYWHERE, {"bloom": ("#1d3a33", "#28513a", "#357041", "#4a8f49", "#69ab55", "#94c767", "#c0df86"), "azalea": LEAF[:6],
                      "grass": ("#2f5a3c", "#3f7542", "#528c47", "#5f9c4b", "#70ab52", "#9acb68")}),
        (MAPLES, {"red": LEAF[1:]}),
        (SPRING_FLOWERS, HIDDEN),
    ),
    "autumn": (
        (EVERYWHERE, {"leaf": ORANGE, "bloom": SCARLET, "willow": YELLOW, "azalea": ("#5a2a20", "#843b25", "#b0562d", "#d17b3b", "#e6a354", "#f4cb82"),
                      "grass": ("#5f5f3a", "#777444", "#8f884c", "#9b9250", "#aa9f58", "#c9ba74"), "reed": ("#5f4a2c", "#80653a", "#a4864a", "#c5a862", "#e0cb8d"),
                      "pad": ("#4d4a2c", "#6a6535", "#8b8240", "#aa9d52", "#c8bb70")}),
        (HEDGES, {"leaf": LEAF}),
        (IRISES, {"leaf": BROWN, "iris": HIDDEN, "gold": HIDDEN}),
        (PADS, {"lotus": HIDDEN, "gold": HIDDEN}),
        ("^park_bloom_(tulip|canola|violet)_", HIDDEN),
    ),
    "winter": (
        (EVERYWHERE, {"leaf": BROWN, "bloom": ("#3f3432", "#574741", "#735f54", "#8f7a6a", "#ab9682", "#c5b29c", "#dfd0ba"),
                      "willow": ("#4d4434", "#665a42", "#837553", "#9e8f67", "#b7a87e", "#cdc099", "#e2d8b8"), "azalea": BROWN[:6],
                      "grass": ("#665a40", "#7f7050", "#998961", "#a5956a", "#b3a477", "#cdbf92"), "reed": STRAW}),
        (HEDGES, {"leaf": HEDGE}),
        (IRISES, {"leaf": BROWN, "iris": HIDDEN, "gold": HIDDEN}),
        (LEAVES, HIDDEN),
        (FLOWERS, HIDDEN),
        (PADS, HIDDEN),
    ),
    "snow": (
        (EVERYWHERE, {"crust": ("#a5b8c5", "#cfdbe1", "#eaf0f1", "#fbfdfc", "#fbfdfc", "#fbfdfc"), "leaf": FROST, "bloom": FROST, "willow": FROST, "azalea": FROST[:6], "reed": FROST[1:6],
                      "pine": ("#17292c", "#203c36", "#35595a", "#7f98a4", "#cfdbe1", "#eef3f4", "#ffffff"),
                      "grass": ("#a9bacd", "#c3d0dd", "#dbe4ea", "#eef3f4", "#f7faf9", "#ffffff"),
                      "path": ("#8a8791", "#a5a3ab", "#bfc0c6", "#d4d8dc", "#e6ebec", "#f6f9f8")}),
        (MAPLES, {"red": FROST[1:]}),
        (ROOFS, {"tile": ("#1c202b", "#33475a", "#7890a3", "#b7c7d1", "#dbe4ea", "#eef3f4", "#ffffff")}),
        (IRISES, {"iris": HIDDEN, "gold": HIDDEN}),
        (FLOWERS, HIDDEN),
        (PADS, HIDDEN),
    ),
}


LOOKS["winter_snow"] = (*LOOKS["snow"], (LEAVES, HIDDEN))
LOOKS.update({look: (*LOOKS.get(look, ()), (TWIGS, HIDDEN)) for look in ("spring", "summer", "autumn", "snow")})


def colors(swaps):
    if swaps is HIDDEN:
        return {tone[1:]: HIDDEN for ramp in RAMPS.values() for tone in ramp}
    listed = {}
    for ramp, tones in swaps.items():
        if tones is not HIDDEN and len(tones) != len(RAMPS[ramp]):
            raise SystemExit("%s needs %d tones" % (ramp, len(RAMPS[ramp])))
        listed.update({old[1:]: HIDDEN if tones is HIDDEN else tones[k][1:] for k, old in enumerate(RAMPS[ramp])})
    return listed


def rules():
    return {look: [{"frames": frames, **({"hidden": True} if swaps is HIDDEN else {"colors": colors(swaps)})} for frames, swaps in listed] for look, listed in LOOKS.items()}

