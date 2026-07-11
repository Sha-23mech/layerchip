"""
LYERCiP - Layer Intelligence Engine
Parses natural language commands and executes layer operations on AutoCAD.
"""
import re

# AutoCAD Color Name -> Index mapping
COLOR_MAP = {
    "red": 1, "yellow": 2, "green": 3, "cyan": 4, "blue": 5,
    "magenta": 6, "white": 7, "grey": 8, "gray": 8, "black": 250,
    "dark grey": 250, "dark gray": 250, "light grey": 9, "light gray": 9,
    "orange": 30, "pink": 11, "purple": 130, "brown": 24,
    "dark red": 12, "dark green": 80, "dark blue": 110,
    "lime": 62, "teal": 90, "navy": 100, "gold": 40, "silver": 254,
}

# Linetype name normalization
LINETYPE_MAP = {
    "continuous": "Continuous",
    "dashed": "DASHED", "dash": "DASHED",
    "dotted": "DOT", "dot": "DOT",
    "dashdot": "DASHDOT", "dash dot": "DASHDOT",
    "center": "CENTER",
    "hidden": "HIDDEN",
    "phantom": "PHANTOM",
    "border": "BORDER",
    "divide": "DIVIDE",
}


class CommandParser:
    """Parse natural language into structured layer commands."""

    def parse(self, text):
        """Returns a dict: {action, layer, color, linetype, ...}"""
        t = text.strip().strip("'\"").strip().lower()

        # STATS & INTELLIGENCE (Specific first)
        if re.match(r"(?:get|show|display)\s+(?:layer\s+)?stats", t):
            return {"action": "stats"}
        if re.match(r"which\s+layer\s+has\s+the\s+most\s+objects", t):
            return {"action": "stats"}
        if re.match(r"find\s+empty\s+layers", t):
            return {"action": "find_empty"}

        # GLOBAL ACTIONS
        if re.match(r"(?:turn\s+on|show)\s+all(?:\s+layers?)?", t):
            return {"action": "on_all"}
        if re.match(r"(?:thaw)\s+all(?:\s+layers?)?", t):
            return {"action": "thaw_all"}
        if re.match(r"(?:unlock)\s+all(?:\s+layers?)?", t):
            return {"action": "unlock_all"}

        # STANDARDS
        if re.match(r"(?:apply|load)\s+(?:structural\s+)?standards?", t):
            return {"action": "standards"}

        # DIMENSIONS
        m = re.match(r"(?:set|change|make)\s+(?:all\s+)?(?:dimension|dim)s?\s+text\s+(?:size|height)\s+(?:to\s+)?([0-9.]+)", t)
        if m:
            try:
                size = float(m.group(1))
                return {"action": "dim_text_size", "size": size}
            except ValueError:
                pass # Fall through to unknown if it's not a valid float

        # LIST
        if re.match(r"^(list|show|get|display)\s+(all\s+)?layers?", t):
            return {"action": "list"}

        # CREATE: "create layer FOOTING-REBAR color green linetype dashed"
        m = re.match(r"(?:create|add|new)\s+(?:layer\s+)?([A-Za-z0-9_-]+)(.*)", t)
        if m:
            cmd = {"action": "create", "layer": m.group(1).upper()}
            self._extract_props(m.group(2), cmd)
            return cmd

        # DELETE: "delete layer XYZ"
        m = re.match(r"(?:delete|remove)\s+(?:layer\s+)?([A-Za-z0-9_-]+)", t)
        if m:
            return {"action": "delete", "layer": m.group(1).upper()}

        # RENAME: "rename layer OLD to NEW"
        m = re.match(r"rename\s+(?:layer\s+)?([A-Za-z0-9_-]+)\s+(?:to|as)\s+([A-Za-z0-9_-]+)", t)
        if m:
            return {"action": "rename", "layer": m.group(1).upper(), "new_name": m.group(2).upper()}

        # BULK RENAME: "rename all layers starting with C- to CIVIL-"
        m = re.match(r"rename\s+all\s+layers\s+starting\s+with\s+(.+?)\s+to\s+(.+)", t)
        if m:
            return {"action": "bulk_rename", "old_prefix": m.group(1).strip(), "new_prefix": m.group(2).strip()}

        # SET / CHANGE / MAKE: "set SLAB-EDGE to red" or "make SLAB-EDGE red"
        # Also handles: "set SLAB-EDGE color red linetype dashed"
        m = re.match(
            r"(?:set|change|make|update)\s+(?:layer\s+)?([A-Za-z0-9_*-]+)\s+(?:to\s+|as\s+|color\s+)?(.*)",
            t
        )
        if m:
            layer_pattern = m.group(1).upper()
            cmd = {"action": "modify", "layer": layer_pattern}
            self._extract_props(m.group(2), cmd)
            # If only a color name was given after "to"
            if "color" not in cmd:
                rest = m.group(2).strip()
                for cname, cidx in COLOR_MAP.items():
                    if rest.startswith(cname):
                        cmd["color"] = cidx
                        break
            return cmd

        # BULK: "make all rebar layers cyan"
        m = re.match(r"(?:set|change|make)\s+all\s+(.+?)\s+layers?\s+(?:to\s+)?(\w+)", t)
        if m:
            keyword = m.group(1).strip()
            color_name = m.group(2).strip()
            color_idx = COLOR_MAP.get(color_name)
            if color_idx is not None:
                return {"action": "bulk_modify", "keyword": keyword.upper(), "color": color_idx}

        # FREEZE / THAW / LOCK / UNLOCK / ON / OFF
        for act in ["freeze", "thaw", "lock", "unlock"]:
            m = re.match(rf"{act}\s+(?:layer\s+)?([A-Za-z0-9_*-]+)", t)
            if m:
                return {"action": act, "layer": m.group(1).upper()}

        m = re.match(r"turn\s+(on|off)\s+(?:layer\s+)?([A-Za-z0-9_*-]+)", t)
        if m:
            return {"action": "on" if m.group(1) == "on" else "off", "layer": m.group(2).upper()}

        # ISOLATE
        m = re.match(r"isolate\s+(?:layer\s+)?([A-Za-z0-9_*-]+)", t)
        if m:
            return {"action": "isolate", "layer": m.group(1).upper()}

        # PURGE
        if re.match(r"(?:purge|cleanup)\s+(?:layers?)?", t):
            return {"action": "purge"}

        # MOVE ENTITIES: "move everything from layer 0 to S-FTG"
        m = re.match(r"move\s+(?:everything|objects)\s+from\s+(?:layer\s+)?([A-Za-z0-9_*-]+)\s+to\s+(?:layer\s+)?([A-Za-z0-9_*-]+)", t)
        if m:
            return {"action": "move", "source": m.group(1).upper(), "target": m.group(2).upper()}

        # MERGE: "merge layer OLD into NEW"
        m = re.match(r"merge\s+(?:layer\s+)?([A-Za-z0-9_*-]+)\s+into\s+(?:layer\s+)?([A-Za-z0-9_*-]+)", t)
        if m:
            return {"action": "merge", "source": m.group(1).upper(), "target": m.group(2).upper()}

        # TRANSPARENCY: "set transparency of layer WALLS to 50"
        m = re.match(r"(?:set|change)\s+transparency\s+(?:of\s+)?(?:layer\s+)?([A-Za-z0-9_*-]+)\s+to\s+(\d+)", t)
        if m:
            return {"action": "transparency", "layer": m.group(1).upper(), "value": int(m.group(2))}

        # PLOTTABLE
        m = re.match(r"make\s+(?:layer\s+)?([A-Za-z0-9_*-]+)\s+(non-plottable|plottable|not\s+plottable)", t)
        if m:
            val = "plottable" in m.group(2) and "non" not in m.group(2) and "not" not in m.group(2)
            return {"action": "plottable", "layer": m.group(1).upper(), "value": val}

        return {"action": "unknown", "raw": text}

    def _extract_props(self, text, cmd):
        """Extract color and linetype from remaining text."""
        t = text.strip().lower()
        # Color
        for cname, cidx in sorted(COLOR_MAP.items(), key=lambda x: -len(x[0])):
            if f"color {cname}" in t or f"colour {cname}" in t or t.strip() == cname:
                cmd["color"] = cidx
                break
        # Color by index: "color 4"
        m = re.search(r"colou?r\s+(\d+)", t)
        if m and "color" not in cmd:
            cmd["color"] = int(m.group(1))
        # Linetype
        for ltname, ltval in LINETYPE_MAP.items():
            if f"linetype {ltname}" in t or f"line type {ltname}" in t:
                cmd["linetype"] = ltval
                break
