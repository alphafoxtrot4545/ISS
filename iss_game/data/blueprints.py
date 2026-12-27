"""Factory blueprints: the size of each part, and where the parts go in each module.

Parts join up into something like the real hardware: hull sections end to end, masts on top, supports below. These are
drawn from the parts lists and NASA photos, not copied from the LEGO instructions. The drawing of each part is in
web/static/js/student/parts.js.
"""
BOARD_WIDTH, BOARD_HEIGHT = 900, 280

# part -> (what it is, width, height)
SHAPES = {
    "1": ("hull section", 130, 56), "2": ("hull section", 110, 56), "3": ("hull section", 130, 50),
    "4a": ("hull section", 104, 50), "4b": ("hull section", 90, 50), "8": ("hull section", 110, 60),
    "13": ("hull section", 150, 60), "5": ("connector", 50, 40), "6": ("truss", 420, 44), "7": ("truss", 300, 44),
    "9": ("pressure housing", 60, 60), "10": ("solar panel", 260, 54), "11": ("solar panel", 200, 54),
    "12": ("solar panel", 170, 54), "14": ("solar panel", 140, 54), "15": ("solar panel", 110, 54),
    "16": ("docking ring", 50, 50), "18": ("docking ring", 44, 44), "17": ("support panel", 80, 26),
    "26": ("support panel", 80, 20), "28": ("support panel", 70, 26), "30": ("support panel", 90, 26),
    "32": ("support panel", 100, 20), "19": ("upright pole", 16, 80), "22": ("upright pole", 16, 70),
    "20": ("equipment arm", 120, 18), "21": ("dock support", 50, 30), "23": ("dock support", 60, 36),
    "31": ("dock support", 56, 30), "24": ("antenna mount", 60, 34), "25": ("antenna dish", 64, 50),
    "27": ("equipment mount", 60, 46), "29": ("truss support", 120, 30), "33": ("equipment box", 70, 40),
}

# One layout per module, in launch order: (part, x, y) of each part's top left corner. Each layout is centered on the
# board, so only the positions relative to each other matter.
_LAYOUTS = [
    [("9", 0, 0), ("9", 60, 0)],                                                                    # C&C
    [("26", 25, -20), ("26", 195, -20), ("1", 0, 0), ("5", 130, 8), ("2", 180, 0), ("28", 30, 56),
     ("29", 175, 56)],                                                                              # Hab 1
    [("32", 15, -20), ("32", 195, -20), ("1", 0, 0), ("5", 130, 8), ("1", 180, 0), ("2", 310, 0),
     ("31", 127, 48), ("29", 185, 56)],                                                             # Hab 2
    [("7", 0, 0)],                                                                                  # Truss 10
    [("10", 0, 0), ("28", 260, 14), ("10", 330, 0)],                                                # Solar 1
    [("21", 135, -32), ("1", 0, 0), ("9", 130, -2), ("8", 190, -2), ("18", 300, 6), ("23", 130, 58)],   # Docking
    [("6", 0, 0)],                                                                                  # Truss C16
    [("25", 98, -14), ("19", 122, 36), ("24", 100, 116), ("22", 255, 101), ("33", 30, 160), ("9", 100, 150),
     ("20", 160, 171)],                                                                             # Comm
    [("6", 0, 0)],                                                                                  # Truss S16
    [("12", 0, 0), ("12", 170, 0), ("14", 30, 62), ("14", 170, 62)],                                # Solar 2
    [("11", 0, 0), ("11", 200, 0)],                                                                 # Solar 3
    [("30", 137, -26), ("30", 304, -26), ("3", 0, 0), ("4a", 130, 0), ("4b", 234, 0), ("3", 324, 0),
     ("17", 25, 50), ("17", 349, 50), ("16", 454, 38), ("3", 0, 76), ("4b", 130, 76), ("4a", 220, 76),
     ("3", 324, 76)],                                                                               # Hab 3
    [("12", 0, 0), ("12", 170, 0)],                                                                 # Solar 4
    [("14", 0, 0), ("14", 140, 0)],                                                                 # Solar 5
    [("28", 20, -24), ("33", 150, -40), ("2", 0, 2), ("13", 110, 0), ("8", 260, 0), ("20", 370, 21),
     ("27", 155, 60)],                                                                              # Science
    [("15", 0, 0), ("15", 110, 0)],                                                                 # Solar 6
]


def _lay_out(layout):
    """Turn a layout into slots: {part, x, y, w, h}, centered on the board."""
    slots = [{"part": p, "x": x, "y": y, "w": SHAPES[p][1], "h": SHAPES[p][2]} for p, x, y in layout]
    left, top = min(s["x"] for s in slots), min(s["y"] for s in slots)
    width, height = max(s["x"] + s["w"] for s in slots) - left, max(s["y"] + s["h"] for s in slots) - top
    for s in slots:
        s["x"] += (BOARD_WIDTH - width) / 2 - left
        s["y"] += (BOARD_HEIGHT - height) / 2 - top
    return slots


BLUEPRINTS = [_lay_out(layout) for layout in _LAYOUTS]
