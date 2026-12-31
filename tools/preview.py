"""Draw a preset's interface from its XML, as the guide describes it.

This is a check and a README picture, not a screenshot. The player sets menus in
its own font, traces the real sound, and covers the bottom with a keyboard.
"""

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import controls as c
import panel

SCALE = panel.SCALE
OVER = 3  # vector layers are drawn this much larger, then reduced


def argb(text, opacity=1.0):
    text = text.lstrip("#")
    a, r, g, b = (int(text[i : i + 2], 16) for i in (0, 2, 4, 6))
    return r, g, b, round(a * opacity)


def layer(size):
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def ray(cx, cy, angle, r1, r2):
    a = np.radians(angle)
    return [cx + np.sin(a) * r1, cy - np.cos(a) * r1, cx + np.sin(a) * r2, cy - np.cos(a) * r2]


def draw_knob(style, size, position, folder):
    n = size * OVER
    unit = n / 100
    out, _ = layer((n, n))
    start, end = float(style.get("startAngle", -135)), float(style.get("endAngle", 135))
    for part in style:
        image, draw = layer((n, n))
        opacity = float(part.get("opacity", 1))
        if part.tag == "ticks":
            for angle in np.linspace(start, end, int(part.get("count"))):
                line = [v * unit for v in ray(50, 50, angle, float(part.get("r1")), float(part.get("r2")))]
                draw.line(line, fill=argb(part.get("color"), opacity), width=max(1, round(float(part.get("width")) * unit)))
        elif part.tag == "circle":
            r = float(part.get("r"))
            draw.ellipse([(50 - r) * unit, (50 - r) * unit, (50 + r) * unit, (50 + r) * unit], fill=argb(part.get("fill"), opacity))
        elif part.tag == "image":
            w, h = round(float(part.get("w")) * unit), round(float(part.get("h")) * unit)
            picture = Image.open(folder / part.get("path")).convert("RGBA").resize((w, h), Image.LANCZOS)
            image.paste(picture, (round(float(part.get("x")) * unit), round(float(part.get("y")) * unit)))
        elif part.tag == "pointer":
            angle = start + (end - start) * position
            line = [v * unit for v in ray(50, 50, angle, float(part.get("r1")), float(part.get("r2")))]
            width = float(part.get("width")) * unit
            colour = argb(part.get("color"), opacity)
            draw.line(line, fill=colour, width=round(width))
            for x, y in (line[:2], line[2:]):
                draw.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=colour)
        else:
            raise ValueError(f"preview cannot draw <{part.tag}>")
        out = Image.alpha_composite(out, image)
    return out.resize((size, size), Image.LANCZOS)


def draw_fader(style, width, height, position):
    w, h = width * OVER, height * OVER
    unit = w / 100  # percent of the slider's thickness
    out, _ = layer((w, h))
    longest = max(float(p.get("length", 20)) for p in style if p.tag == "thumb") * unit
    top, bottom = longest / 2, h - longest / 2
    at = bottom + (top - bottom) * position
    for part in style:
        image, draw = layer((w, h))
        opacity = float(part.get("opacity", 1))
        if part.tag == "ticks":
            half = float(part.get("thickness")) * unit / 2
            for y in np.linspace(top, bottom, int(part.get("count"))):
                draw.line([w / 2 - half, y, w / 2 + half, y], fill=argb(part.get("color"), opacity), width=round(float(part.get("width")) * unit))
        elif part.tag in ("track", "thumb"):
            half = float(part.get("thickness")) * unit / 2
            if part.tag == "track":
                box = [w / 2 - half, 0, w / 2 + half, h - 1]
            else:
                reach = float(part.get("length")) * unit / 2
                box = [w / 2 - half, at - reach, w / 2 + half, at + reach]
            radius = min(box[2] - box[0], box[3] - box[1]) * float(part.get("radius", 0)) / 100
            for shadow in part.findall("shadow"):
                under, under_draw = layer((w, h))
                under_draw.rounded_rectangle(box, radius, fill=argb(shadow.get("color")))
                out = Image.alpha_composite(out, under.filter(ImageFilter.GaussianBlur(float(shadow.get("blur")) * unit / 2)))
            outline = argb(part.get("outlineColor")) if part.get("outlineColor") else None
            draw.rounded_rectangle(box, radius, fill=argb(part.get("fill"), opacity), outline=outline,
                                   width=round(float(part.get("outlineWidth", 0)) * unit))
        out = Image.alpha_composite(out, image)
    return out.resize((width, height), Image.LANCZOS)


def draw_menu(node):
    w, h = int(node.get("width")) * SCALE, int(node.get("height")) * SCALE
    image, draw = layer((w, h))
    draw.rectangle([0, 0, w, h], fill=argb(node.get("backgroundColor")))
    colour = argb(node.get("textColor"))
    text = node.findall("option")[int(node.get("value")) - 1].get("name")
    draw.text((9 * SCALE, h / 2), text, font=panel.font(int(node.get("textSize"))), fill=colour, anchor="lm")
    x, y, r = w - 15 * SCALE, h / 2, 4 * SCALE
    draw.line([x - r, y - r / 2, x, y + r / 2, x + r, y - r / 2], fill=colour, width=SCALE + 1, joint="curve")
    return image


def draw_scope(node, wave):
    w, h = int(node.get("width")) * SCALE, int(node.get("height")) * SCALE
    image = Image.new("RGBA", (w, h), argb(node.get("backgroundColor")))
    big, draw = layer((w * OVER, h * OVER))
    xs = np.linspace(0, w * OVER, len(wave))
    ys = h * OVER * (0.5 - 0.40 * wave)
    draw.line(list(zip(xs, ys)), fill=argb(node.get("waveColor")), width=round(float(node.get("lineThickness")) * SCALE * OVER), joint="curve")
    return Image.alpha_composite(image, big.resize((w, h), Image.LANCZOS))


def trace():
    """Three cycles of a filtered two-saw sound, only to show where the wave appears."""
    t = np.linspace(0, 3, 900)
    n = np.arange(1, 13)[:, None]
    fade = 1 / (1 + (n / 5) ** 3)
    wave = (np.sin(2 * np.pi * n * t) / n * fade).sum(0) + 0.6 * (np.sin(2 * np.pi * n * t * 1.012 + 0.6) / n * fade).sum(0)
    return wave / np.abs(wave).max()


def render(preset, positions=None, bars=None):
    """Draw `preset`. `positions` overrides knob and fader travel, 0 to 1, by tag; `bars` fills pad cells."""
    preset = Path(preset)
    ui = ET.parse(preset).getroot().find("ui")
    styles = {node.get("id"): node for node in ui.find("controlStyles")}
    canvas = Image.new("RGBA", (int(ui.get("width")) * SCALE, int(ui.get("height")) * SCALE), argb(ui.get("bgColor")))
    for node in ui.find("tab"):
        x, y, w, h = (int(node.get(k)) for k in ("x", "y", "width", "height"))
        size = w * SCALE, h * SCALE
        if node.tag == "image":
            picture = Image.open(preset.parent / node.get("path")).convert("RGBA").resize(size, Image.LANCZOS)
        elif node.tag == "rectangle":
            length = round((bars or {}).get(node.get("tags"), 0) * c.cell_bar(0, 0)[2]) or w
            if length:
                canvas.alpha_composite(Image.new("RGBA", (length * SCALE, h * SCALE), argb(node.get("fillColor"))), (x * SCALE, y * SCALE))
            continue
        elif node.tag == "oscilloscope":
            picture = draw_scope(node, trace())
        elif node.tag == "menu":
            picture = draw_menu(node)
        elif node.tag == "button":
            shown = [p for p in styles[node.get("controlStyle")] if p.get("state") == node.get("value")]
            picture = Image.open(preset.parent / shown[0].get("path")).convert("RGBA").resize(size, Image.LANCZOS)
        elif node.tag == "control":
            low, high = float(node.get("minValue")), float(node.get("maxValue"))
            position = (float(node.get("value")) - low) / (high - low)
            position = (positions or {}).get(node.get("tags"), position)
            style = styles[node.get("controlStyle")]
            if style.tag == "knobStyle":
                picture = draw_knob(style, size[0], position, preset.parent)
            else:
                picture = draw_fader(style, *size, position)
        else:
            raise ValueError(f"preview cannot draw <{node.tag}>")
        canvas.alpha_composite(picture, (x * SCALE, y * SCALE))
    return canvas.convert("RGB")
