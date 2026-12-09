"""Draws the app icon from the Material "eco" leaf (the one on the language screen).

Run from 2_mobile_app_flutter/ with any Python that has Pillow:
    ../1_backend_server/.venv/bin/python tool/make_icon.py
then:  dart run flutter_launcher_icons
Material Icons font: Apache License 2.0 (in the Flutter SDK, bin/cache/artifacts/material_fonts).
"""
import glob
import os
from PIL import Image, ImageDraw, ImageFont

GREEN = (0x21, 0x6B, 0x45, 255)
SIZE = 1024
sdk = os.path.dirname(os.path.dirname(os.path.realpath(os.popen("command -v flutter").read().strip())))
font_path = glob.glob(os.path.join(sdk, "bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf"))[0]
LEAF = chr(0xE217)  # Icons.eco


def leaf(canvas: Image.Image, box: int) -> None:
    """White leaf, centred, about `box` pixels high."""
    font = ImageFont.truetype(font_path, box)
    draw = ImageDraw.Draw(canvas)
    l, t, r, b = draw.textbbox((0, 0), LEAF, font=font)
    draw.text(((SIZE - (r - l)) / 2 - l, (SIZE - (b - t)) / 2 - t), LEAF, font=font, fill="white")


# Full icon (iOS, web, older Android): green rounded square. iOS rounds the corners itself, so no corners there.
full = Image.new("RGBA", (SIZE, SIZE), GREEN)
leaf(full, 640)
full.convert("RGB").save("assets/icon/icon.png")

# Android adaptive icon: leaf only, inside the safe middle area; the green background is set in pubspec.yaml.
fg = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
leaf(fg, 620)
fg.save("assets/icon/icon_foreground.png")
print("written assets/icon/icon.png and icon_foreground.png")
