"""Paint the panel: hammertone enamel under one lamp, engraved lettering, shadows.

Everything is lit by the same lamp, up and to the left of the panel. The lamp is
near, so shadows on the left are short and those on the right are long. The caps
carry their own shading; the shadows they throw belong to the panel.
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

import controls as c

SCALE = 2
HERE = Path(__file__).parent

IVORY = (0xF1, 0xEC, 0xDD)
INK = (0x14, 0x12, 0x10)
WELL = (0x0D, 0x12, 0x11)
RED = (0xA8, 0x3C, 0x28)
GLASS = (0x10, 0x20, 0x1C)
ENAMEL = (0x4A, 0x60, 0x5D)

LAMP = np.array([250.0, -260.0, 620.0])  # panel pixels: right, down, towards you
KNOB_HEIGHT = 13.0
LAMP_COLOUR = np.array([1.07, 1.0, 0.90])  # a tungsten lamp; the fill light is cooler
FILL_COLOUR = np.array([0.92, 1.0, 1.06])


def linear(rgb):
    return (np.asarray(rgb, float) / 255) ** 2.2


def encode(image):
    return (np.clip(image, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)


@lru_cache(None)
def font(size, face="routed-gothic"):
    return ImageFont.truetype(str(HERE / "fonts" / f"{face}.ttf"), round(size * SCALE))


def hammertone(width, height, rng):
    """Height map of hammertone paint: shallow pools that meet in soft ridges."""
    cell = 4
    noise = rng.random((height // cell + 1, width // cell + 1))
    seeds = noise == ndimage.maximum_filter(noise, size=5)
    points = np.ones((height, width), bool)
    ys, xs = np.nonzero(seeds)
    points[np.clip(ys * cell + rng.integers(0, cell, ys.size), 0, height - 1),
           np.clip(xs * cell + rng.integers(0, cell, xs.size), 0, width - 1)] = False
    distance = np.minimum(ndimage.distance_transform_edt(points), 11)
    return ndimage.gaussian_filter(distance, 2.4)


def enamel():
    width, height = c.WIDTH * SCALE, c.HEIGHT * SCALE
    rng = np.random.default_rng(1968)
    relief = hammertone(width, height, rng)
    slope_y, slope_x = np.gradient(relief)
    strength = 0.26
    normal = np.dstack([-strength * slope_x, -strength * slope_y, np.ones_like(relief)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)

    y, x = np.mgrid[0:height, 0:width] / SCALE
    to_lamp = np.dstack([LAMP[0] - x, LAMP[1] - y, np.full_like(x, LAMP[2])])
    distance = np.linalg.norm(to_lamp, axis=2, keepdims=True)
    to_lamp /= distance
    falloff = (730 / distance[..., 0]) ** 2
    diffuse = np.clip((normal * to_lamp).sum(2), 0, 1)
    halfway = to_lamp + [0, 0, 1]
    halfway /= np.linalg.norm(halfway, axis=2, keepdims=True)
    gloss = np.clip((normal * halfway).sum(2), 0, 1) ** 90

    light = 0.26 * FILL_COLOUR + 0.90 * (diffuse * falloff)[..., None] * LAMP_COLOUR
    return linear(ENAMEL) * light + 0.016 * (gloss * falloff)[..., None] * LAMP_COLOUR


def soft_mask(draw_shape, blur):
    mask = Image.new("L", (c.WIDTH * SCALE, c.HEIGHT * SCALE), 0)
    draw_shape(ImageDraw.Draw(mask))
    if blur:
        mask = mask.filter(ImageFilter.GaussianBlur(blur * SCALE))
    return np.asarray(mask, float)[..., None] / 255


def scaled(*values):
    return [v * SCALE for v in values]


def shadow_offset(x, y, height=KNOB_HEIGHT):
    """Where the lamp throws the top of something `height` pixels tall."""
    reach = height / (LAMP[2] - height)
    return (x - LAMP[0]) * reach, (y - LAMP[1]) * reach


def cap_radius(control):
    return control.w * 0.38 * 0.96


def cast_shadows(image):
    for control in c.CONTROLS:
        if control.kind not in ("knob", "button"):
            continue
        x, y = control.centre
        tall = KNOB_HEIGHT * {"main": 1.9}.get(control.look, 1.0) * (0.45 if control.kind == "button" else 1)
        dx, dy = shadow_offset(x, y, tall)

        def shape(draw):
            # A smear from the foot of the cap to the shadow of its top edge.
            for step in np.linspace(0, 1, 9):
                sx, sy = x + dx * step, y + dy * step
                if control.kind == "knob":
                    r = cap_radius(control)
                    draw.ellipse(scaled(sx - r, sy - r, sx + r, sy + r), fill=255)
                else:
                    hw, hh = control.w / 2, control.h / 2
                    draw.rounded_rectangle(scaled(sx - hw, sy - hh, sx + hw, sy + hh), 6 * SCALE, fill=255)

        image *= 1 - 0.62 * soft_mask(shape, 1.6 + tall * 0.10)
    return image


def groove(image, x1, y1, x2, y2):
    """An engraved line: a dark cut with a lit far edge."""
    dark = soft_mask(lambda d: d.line(scaled(x1, y1, x2, y2), fill=255, width=SCALE), 0.25)
    across = (0, 1) if y1 == y2 else (1, 0)
    lit = soft_mask(lambda d: d.line(
        scaled(x1 + across[0], y1 + across[1], x2 + across[0], y2 + across[1]), fill=255, width=SCALE), 0.25)
    image *= 1 - 0.68 * dark
    image += 0.10 * lit * linear(IVORY)
    return image


def well(image, x, y, w, h, radius=5):
    """A recess with a thin ivory frame, for menus and the screen."""
    def frame(draw):
        draw.rounded_rectangle(scaled(x - 2.5, y - 2.5, x + w + 2.5, y + h + 2.5), (radius + 2) * SCALE, fill=255)

    def inside(draw):
        draw.rounded_rectangle(scaled(x - 1.5, y - 1.5, x + w + 1.5, y + h + 1.5), (radius + 1) * SCALE, fill=255)

    outer, inner = soft_mask(frame, 0.2), soft_mask(inside, 0.2)
    image = image * (1 - outer) + linear(IVORY) * 0.72 * outer
    return image * (1 - inner) + linear(WELL) * inner


def write(draw, x, y, text, size, face="routed-gothic", anchor="mm"):
    draw.text((x * SCALE, y * SCALE), text, font=font(size, face), fill=255, anchor=anchor)


LABEL, TITLE = 13, 14.5


def label_place(control):
    """Centre of a control's label, or None if it has none of its own."""
    x, _ = control.centre
    if control.look == "main":
        return x, control.y - 34
    if control.kind in ("menu", "button"):
        return x, control.y - 16
    return x, control.y - 10


def cutoff_marks():
    """The numbers round the cutoff knob: text, x, y."""
    control = c.BY_TAG["cutoff"]
    x, y = control.centre
    marks = []
    for text, hz in (("100", 100), ("1k", 1000), ("10k", 10000)):
        angle = np.radians(-135 + 270 * c.cutoff_position(hz))
        reach = control.w * 0.5 + 11
        marks.append((text, x + np.sin(angle) * reach, y - np.cos(angle) * reach))
    return marks


def lettering(draw):
    for text, x, y in c.TITLES:
        write(draw, x, y, text, TITLE, "routed-gothic-wide")
    for control in c.CONTROLS:
        write(draw, *label_place(control), control.label, LABEL)
    for text, x, y in cutoff_marks():
        write(draw, x, y, text, 12.5)
    write(draw, 20, 492, "modSynth", 30, "routed-gothic-wide", "lm")


def ground():
    """The finished panel before any lettering."""
    image = cast_shadows(enamel())
    for rule in c.RULES:
        image = groove(image, *rule)
    for control in c.CONTROLS:
        if control.kind == "menu":
            image = well(image, control.x, control.y, control.w, control.h)
    x, y, w, h = c.SCOPE
    return well(image, x - 14, y - 7, w + 28, h + 14, 12)


def panel():
    image = ground()
    cut = soft_mask(lettering, 0)
    # Lettering is cut into the paint: a hairline of shade on the side nearest the lamp.
    shade = np.roll(cut, (-1, -1), (0, 1))
    image *= 1 - 0.45 * shade
    return image * (1 - cut) + linear(IVORY) * cut


def cap(size, inlay=None, flutes=36):
    """A bakelite knob seen from the front: fluted skirt, domed top."""
    over = 3
    n = size * over
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, angle = np.hypot(x, y), np.arctan2(y, x)
    rim = 0.96 - 0.022 * (0.5 + 0.5 * np.cos(angle * flutes)) ** 2
    shoulder, top = 0.84, 0.70

    # Height profile: a steep skirt, a rounded shoulder, a very slightly domed top.
    slope = np.where(r > shoulder, 3.2, np.where(r > top, 3.2 * (r - top) / (shoulder - top), 0.10 * r / top))
    ripple = np.where(r > shoulder, 1.5 * np.sin(angle * flutes), 0)
    ux, uy = x / np.maximum(r, 1e-6), y / np.maximum(r, 1e-6)
    normal = np.dstack([slope * ux - ripple * uy * 0.6, slope * uy + ripple * ux * 0.6, np.ones_like(r)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    lamp = np.array([-0.48, -0.66, 0.58])
    lamp /= np.linalg.norm(lamp)
    halfway = lamp + [0, 0, 1]
    halfway /= np.linalg.norm(halfway)
    diffuse = np.clip(normal @ lamp, 0, 1)
    gloss = np.clip(normal @ halfway, 0, 1)

    base = np.broadcast_to(linear(INK), (n, n, 3)).copy()
    if inlay:
        base[r < 0.60] = linear(inlay)
    colour = base * (0.45 + 0.95 * diffuse)[..., None]
    colour += ((0.16 if inlay is None else 0.05) * gloss**26 + 0.012 * diffuse)[..., None]
    if inlay:  # the seam round the inlay
        colour *= (1 - 0.6 * np.exp(-(((r - 0.60) / 0.012) ** 2)))[..., None]
    alpha = np.clip((rim - r) * n / 2, 0, 1)
    rgba = np.dstack([encode(colour), (alpha * 255).astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA").resize((size, size), Image.LANCZOS)


def key(text, lit):
    """A push button, 72 by 40, with its state cut into the face."""
    w, h = 72 * SCALE, 40 * SCALE
    over = 3
    mask = Image.new("L", (w * over, h * over), 0)
    ImageDraw.Draw(mask).rounded_rectangle([over, over, w * over - over, h * over - over], 6 * SCALE * over, fill=255)
    inside = ndimage.distance_transform_edt(np.asarray(mask) > 127) / over
    height = np.minimum(inside, 7) / 7
    sy, sx = np.gradient(ndimage.gaussian_filter(np.sin(height * np.pi / 2) * 5 * over, over))
    normal = np.dstack([-sx, -sy, np.ones_like(sx)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    lamp = np.array([-0.48, -0.66, 0.58])
    diffuse = np.clip(normal @ (lamp / np.linalg.norm(lamp)), 0, 1)
    colour = linear(INK) * (0.5 + 1.1 * diffuse)[..., None] + 0.035 * (diffuse**3)[..., None]
    image = Image.fromarray(np.dstack([encode(colour), np.asarray(mask)]), "RGBA").resize((w, h), Image.LANCZOS)
    draw = ImageDraw.Draw(image)
    draw.text((w / 2, h / 2), text, font=font(14), fill=IVORY if lit else (0x9A, 0x95, 0x88), anchor="mm")
    return image


def graticule():
    x, y, w, h = c.SCOPE
    image = Image.new("RGBA", (w * SCALE, h * SCALE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    line = (*IVORY, 34)
    for step in range(20, w, 20):
        draw.line(scaled(step, 0, step, h), fill=(*IVORY, 70) if step == w // 2 else line, width=1)
    for step in range(20, h, 20):
        draw.line(scaled(0, step, w, step), fill=(*IVORY, 70) if step == h // 2 else line, width=1)
    # A window reflected in the glass, on the lamp's side.
    glare = Image.new("L", image.size, 0)
    ImageDraw.Draw(glare).polygon(scaled(0, 0, 78, 0, 34, h, 0, h), fill=16)
    glare = glare.filter(ImageFilter.GaussianBlur(5 * SCALE))
    sheen = Image.new("RGBA", image.size, (*IVORY, 0))
    sheen.putalpha(glare)
    return Image.alpha_composite(image, sheen)


def build(library):
    folder = Path(library) / "Images"
    folder.mkdir(parents=True, exist_ok=True)
    images = {
        "panel": Image.fromarray(encode(panel())),
        "cap": cap(160), "cap-red": cap(160, RED), "cap-main": cap(320, flutes=60),
        "slope-24": key("24 dB", True), "slope-12": key("12 dB", True),
        "drive-off": key("Drive off", False), "drive-on": key("Drive on", True),
        "graticule": graticule(),
    }
    for name, image in images.items():
        image.save(folder / f"{name}.png", optimize=False)
