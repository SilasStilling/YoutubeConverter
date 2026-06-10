"""Discord "Dark" theme palette and shared sizing for the GUI.

Single source of truth for the look. Tweak colors/sizes here and the whole
window follows. Values mirror Discord's dark theme.
"""

from __future__ import annotations

# ---- Colors ----------------------------------------------------------------

WINDOW_BG = "#313338"      # main window body
TITLEBAR_BG = "#1e1f22"    # dark title bar (Windows)
FIELD_BG = "#1e1f22"       # entries, dropdowns, progress trough
FIELD_BORDER = "#1e1f22"   # keep borders flush with the fill (flat look)

PRIMARY = "#5865f2"        # blurple primary button
PRIMARY_HOVER = "#4752c4"
SECONDARY = "#4e5058"      # secondary button (Browse)
SECONDARY_HOVER = "#6d6f78"

SUCCESS = "#23a55a"        # progress fill / success
ERROR = "#ed4245"          # error accent

TEXT_PRIMARY = "#f2f3f5"   # headings
TEXT_BODY = "#dbdee1"      # body text
TEXT_MUTED = "#b5bac1"     # labels / status
TEXT_PLACEHOLDER = "#87898c"

ICON_BG = PRIMARY          # circular header icon background

# ---- Sizing ----------------------------------------------------------------

CORNER_RADIUS = 8          # rounded corners on fields/buttons
FIELD_HEIGHT = 38
BUTTON_HEIGHT = 44

PAD_X = 24
PAD_Y = 22

# ---- Fonts (family, size, weight) ------------------------------------------
# CustomTkinter resolves unknown families to a sensible default, so these are
# safe on machines without Discord's "gg sans".

FONT_FAMILY = "Segoe UI"
TITLE_FONT = (FONT_FAMILY, 18, "bold")
LABEL_FONT = (FONT_FAMILY, 11, "bold")
BODY_FONT = (FONT_FAMILY, 13)
BUTTON_FONT = (FONT_FAMILY, 14, "bold")
STATUS_FONT = (FONT_FAMILY, 12)
