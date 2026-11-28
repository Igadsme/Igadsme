#!/usr/bin/env python3
"""Build the GAD-OS profile assets from the concept artwork and local illustrations.

Run from anywhere:
    python3 scripts/generate_assets.py
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design"
FONTS = ROOT / "scripts" / "fonts"
CONCEPT = DESIGN / "concept.png"
ASSETS = ROOT / "assets"

ACCENT = {
    "violet": (192, 132, 252),
    "cyan": (94, 234, 212),
    "amber": (251, 191, 36),
    "blue": (96, 196, 250),
    "magenta": (232, 150, 255),
}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def rgba(color, alpha: int = 255):
    return (color[0], color[1], color[2], alpha)


def gradient(size, top, bottom) -> Image.Image:
    width, height = size
    column = Image.new("RGBA", (1, height))
    pixels = column.load()
    for y in range(height):
        t = y / max(1, height - 1)
        pixels[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(4))
    return column.resize((width, height), Image.Resampling.BILINEAR)


def rounded_mask(size, radius) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    return mask


def glass_panel(size, radius, top=(16, 24, 36, 255), bottom=(10, 14, 24, 255), border=(120, 210, 230), border_alpha=180) -> Image.Image:
    panel = gradient(size, top, bottom)
    panel.putalpha(rounded_mask(size, radius))
    draw = ImageDraw.Draw(panel)
    draw.rounded_rectangle((1, 1, size[0] - 2, size[1] - 2), radius, outline=rgba(border, border_alpha), width=3)
    return panel


def paste(base: Image.Image, sprite: Image.Image, xy: tuple[int, int]) -> None:
    base.alpha_composite(sprite, xy)


def text_size(draw: ImageDraw.ImageDraw, value: str, face) -> tuple[int, int]:
    box = draw.textbbox((0, 0), value, font=face)
    return box[2] - box[0], box[3] - box[1]


def concept_scale() -> tuple[Image.Image, float]:
    image = Image.open(CONCEPT).convert("RGB")
    return image, image.width / 1024


def crop_concept(box) -> Image.Image:
    image, scale = concept_scale()
    scaled = tuple(int(round(value * scale)) for value in box)
    return image.crop(scaled)


def key_dark(image: Image.Image, threshold: int = 22) -> Image.Image:
    image = image.convert("RGBA")
    pixels = image.load()
    width, height = image.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            peak = max(r, g, b)
            if peak <= threshold:
                pixels[x, y] = (r, g, b, 0)
            elif peak < threshold + 28:
                fade = int(255 * (peak - threshold) / 28)
                pixels[x, y] = (r, g, b, min(a, fade))
    return image


def fade_top(image: Image.Image, portion: float = 0.22) -> Image.Image:
    image = image.convert("RGBA")
    width, height = image.size
    mask = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(mask)
    limit = int(height * portion)
    for y in range(limit):
        draw.line((0, y, width, y), fill=int(255 * (y / max(1, limit))))
    image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
    return image


def fade_edges(image: Image.Image) -> Image.Image:
    """Soften the crop so leftover caption pixels and badge slivers disappear."""
    image = image.convert("RGBA")
    width, height = image.size
    mask = Image.new("L", (width, height), 255)
    pixels = mask.load()
    for y in range(height):
        y_fade = 1.0
        if y < height * 0.18:
            y_fade = y / max(1, height * 0.18)
        elif y > height * 0.88:
            y_fade = (height - 1 - y) / max(1, height * 0.12)
        for x in range(width):
            x_fade = 1.0
            if x < 8:
                x_fade = x / 8
            elif x > width - 9:
                x_fade = (width - 1 - x) / 8
            pixels[x, y] = int(255 * min(1.0, y_fade) * min(1.0, x_fade))
    image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))
    return image


def fit(image: Image.Image, max_w: int, max_h: int) -> Image.Image:
    scale = min(max_w / image.width, max_h / image.height)
    size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    return image.resize(size, Image.Resampling.LANCZOS)


def concept_illustration(box) -> Image.Image:
    card = crop_concept(box)
    width, height = card.size
    # Keep the 3D object and drop the original caption plus the status pill.
    art = card.crop((2, int(height * 0.50), width - 2, int(height * 0.78)))
    return fade_edges(art)


def project_card(title: str, lines: list[str], accent: tuple[int, int, int], status: str, art: Image.Image) -> Image.Image:
    width, height = 560, 700
    card = glass_panel(
        (width, height),
        36,
        top=(18, 26, 40, 255),
        bottom=(8, 12, 22, 255),
        border=accent,
        border_alpha=210,
    )
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((6, 6, width - 7, height - 7), 34, outline=rgba(accent, 50), width=10)
    card = Image.alpha_composite(glow, card)
    draw = ImageDraw.Draw(card)
    draw.text((36, 32), title, font=font("Rajdhani-Bold.ttf", 54), fill=rgba(accent))
    body = font("Rajdhani-Medium.ttf", 30)
    for index, line in enumerate(lines):
        draw.text((36, 104 + index * 36), line, font=body, fill=(226, 234, 244, 255))

    pill_font = font("Rajdhani-SemiBold.ttf", 20)
    pill_w, pill_h = text_size(draw, status, pill_font)
    pill_box = (36, 188, 36 + pill_w + 36, 188 + pill_h + 16)
    draw.rounded_rectangle(pill_box, 14, outline=rgba(accent, 230), width=2)
    draw.ellipse((48, pill_box[1] + 10, 62, pill_box[1] + 24), fill=rgba(accent))
    draw.text((70, pill_box[1] + 6), status, font=pill_font, fill=rgba(accent))

    art = art.convert("RGBA")
    art = fit(art, 510, 420)
    art_x = (width - art.width) // 2
    art_y = 616 - art.height
    paste(card, art, (art_x, art_y))

    draw.rectangle((28, 630, width - 28, 632), fill=rgba(accent, 90))
    draw.text((36, 646), "VIEW PROJECT", font=font("Rajdhani-Bold.ttf", 26), fill=rgba(accent))
    draw_arrow(draw, width - 78, 658, accent)
    return card


def heading(title: str, aside: str, width: int = 1400, accent=(103, 232, 249)) -> Image.Image:
    image = Image.new("RGBA", (width, 86), (0, 0, 0, 0))
    # Opaque dark bar so the heading survives light mode.
    bar = glass_panel((width, 86), 18, top=(10, 16, 26, 255), bottom=(8, 12, 20, 255), border=(40, 80, 96), border_alpha=160)
    image.alpha_composite(bar)
    draw = ImageDraw.Draw(image)
    draw.text((28, 18), "///", font=font("Rajdhani-Bold.ttf", 28), fill=rgba(accent))
    draw.text((92, 14), title, font=font("Rajdhani-Bold.ttf", 40), fill=(244, 248, 252, 255))
    aside_font = font("Rajdhani-SemiBold.ttf", 20)
    aside_w, _ = text_size(draw, aside, aside_font)
    draw.text((width - aside_w - 36, 28), aside, font=aside_font, fill=(150, 196, 214, 255))
    draw.line((28, 72, width - 28, 72), fill=rgba(accent, 120), width=2)
    return image


def draw_arrow(draw: ImageDraw.ImageDraw, x: int, y: int, color, length: int = 28) -> None:
    ink = rgba(color)
    draw.line((x, y, x + length, y), fill=ink, width=3)
    draw.polygon([(x + length - 10, y - 7), (x + length + 2, y), (x + length - 10, y + 7)], fill=ink)


def mono_icon(letter: str, background: tuple[int, int, int], foreground=(255, 255, 255)) -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((4, 4, 92, 92), 22, fill=rgba(background))
    face = font("Rajdhani-Bold.ttf", 42 if len(letter) > 2 else 48)
    tw, th = text_size(draw, letter, face)
    draw.text(((96 - tw) / 2, (96 - th) / 2 - 8), letter, font=face, fill=rgba(foreground))
    return icon


def draw_python() -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    blue, yellow = (55, 118, 171, 255), (255, 212, 59, 255)
    draw.rounded_rectangle((14, 16, 62, 52), 16, fill=blue)
    draw.rectangle((30, 32, 70, 52), fill=blue)
    draw.rounded_rectangle((34, 44, 82, 80), 16, fill=yellow)
    draw.rectangle((26, 44, 58, 64), fill=yellow)
    draw.ellipse((28, 26, 38, 36), fill=(255, 255, 255, 255))
    draw.ellipse((58, 60, 68, 70), fill=(40, 40, 40, 255))
    return icon


def draw_react() -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    base = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base)
    draw.ellipse((8, 34, 88, 62), outline=(97, 218, 251, 255), width=4)
    for angle in (60, 120):
        rotated = base.rotate(angle, resample=Image.Resampling.BICUBIC, center=(48, 48))
        icon.alpha_composite(rotated)
    icon.alpha_composite(base)
    ImageDraw.Draw(icon).ellipse((40, 40, 56, 56), fill=(97, 218, 251, 255))
    return icon


def draw_docker() -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    draw.ellipse((6, 6, 90, 90), fill=(36, 150, 237, 255))
    for row, count in enumerate((2, 3, 3)):
        for col in range(count):
            x = 22 + col * 16
            y = 28 + row * 14
            draw.rounded_rectangle((x, y, x + 12, y + 10), 2, fill=(255, 255, 255, 255))
    draw.pieslice((18, 48, 86, 92), 0, 180, fill=(20, 90, 160, 255))
    return icon


def draw_postgres() -> Image.Image:
    return mono_icon("PG", (51, 103, 145))


def draw_redis() -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((8, 8, 88, 88), 20, fill=(216, 44, 32, 255))
    draw.polygon([(48, 18), (74, 34), (48, 50), (22, 34)], fill=(255, 255, 255, 255))
    draw.polygon([(22, 38), (48, 54), (48, 78), (22, 62)], fill=(255, 220, 214, 255))
    draw.polygon([(74, 38), (48, 54), (48, 78), (74, 62)], fill=(190, 30, 24, 255))
    return icon


def draw_pytorch() -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    draw.ellipse((8, 8, 88, 88), fill=(238, 76, 44, 255))
    draw.polygon([(48, 16), (64, 40), (54, 40), (54, 62), (42, 62), (42, 40), (32, 40)], fill=(255, 255, 255, 255))
    draw.ellipse((40, 58, 56, 74), outline=(255, 255, 255, 255), width=4)
    return icon


def draw_aws() -> Image.Image:
    icon = mono_icon("aws", (35, 47, 62), (255, 153, 0))
    return icon


def draw_actions() -> Image.Image:
    icon = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((8, 8, 88, 88), 22, fill=(24, 32, 48, 255))
    draw.ellipse((22, 30, 40, 48), outline=(103, 232, 249, 255), width=4)
    draw.ellipse((56, 30, 74, 48), outline=(192, 132, 252, 255), width=4)
    draw.ellipse((40, 54, 58, 72), outline=(251, 191, 36, 255), width=4)
    draw.line((40, 39, 56, 39), fill=(180, 210, 230, 255), width=3)
    draw.line((31, 48, 44, 58), fill=(180, 210, 230, 255), width=3)
    draw.line((65, 48, 54, 58), fill=(180, 210, 230, 255), width=3)
    return icon


def tech_icons() -> dict[str, Image.Image]:
    return {
        "Python": draw_python(),
        "TypeScript": mono_icon("TS", (49, 120, 198)),
        "JavaScript": mono_icon("JS", (247, 223, 30), (30, 30, 30)),
        "React": draw_react(),
        "Next.js": mono_icon("N", (18, 18, 22)),
        "FastAPI": mono_icon("API", (0, 150, 136)),
        "NestJS": mono_icon("N", (224, 35, 78)),
        "PostgreSQL": draw_postgres(),
        "Redis": draw_redis(),
        "PyTorch": draw_pytorch(),
        "Docker": draw_docker(),
        "AWS": draw_aws(),
        "GitHub Actions": draw_actions(),
        "ServiceNow": mono_icon("now", (129, 181, 161), (12, 40, 36)),
    }


def save_icons(icons: dict[str, Image.Image]) -> None:
    folder = ASSETS / "icons"
    folder.mkdir(parents=True, exist_ok=True)
    for name, image in icons.items():
        image.save(folder / f"{name.lower().replace('.', '').replace(' ', '-')}.png")


def interest_icon(kind: str, accent: tuple[int, int, int]) -> Image.Image:
    icon = Image.new("RGBA", (72, 72), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    draw.rounded_rectangle((2, 2, 70, 70), 18, fill=rgba(accent, 30), outline=rgba(accent, 220), width=2)
    c = rgba(accent)
    if kind == "ai":
        points = ((22, 44), (36, 20), (52, 40))
        draw.line((*points[0], *points[1]), fill=c, width=3)
        draw.line((*points[1], *points[2]), fill=c, width=3)
        draw.line((*points[0], *points[2]), fill=c, width=3)
        for px, py in points:
            draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=c)
    elif kind == "auto":
        draw.ellipse((16, 16, 56, 56), outline=c, width=3)
        draw.ellipse((30, 30, 42, 42), fill=c)
        draw.line((36, 8, 36, 18), fill=c, width=3)
    elif kind == "science":
        draw.ellipse((28, 14, 44, 30), outline=c, width=3)
        draw.line((36, 30, 36, 58), fill=c, width=3)
        draw.line((22, 40, 50, 40), fill=c, width=3)
        draw.ellipse((16, 46, 30, 60), outline=c, width=3)
        draw.ellipse((42, 46, 56, 60), outline=c, width=3)
    elif kind == "stack":
        for index, y in enumerate((18, 32, 46)):
            draw.rounded_rectangle((16, y, 56, y + 10), 3, outline=c, width=2)
    elif kind == "drone":
        draw.line((20, 22, 52, 50), fill=c, width=3)
        draw.line((52, 22, 20, 50), fill=c, width=3)
        draw.ellipse((30, 30, 42, 42), fill=c)
        for center in ((18, 20), (52, 20), (18, 52), (52, 52)):
            draw.ellipse((center[0] - 7, center[1] - 4, center[0] + 7, center[1] + 4), outline=c, width=2)
    elif kind == "shield":
        draw.polygon([(36, 12), (56, 20), (56, 36), (36, 58), (16, 36), (16, 20)], outline=c, width=3)
        draw.line((26, 34, 34, 42), fill=c, width=3)
        draw.line((34, 42, 48, 26), fill=c, width=3)
    return icon


def now_building() -> Image.Image:
    width, height = 760, 980
    panel = glass_panel((width, height), 32, border=(64, 196, 206), border_alpha=200)
    draw = ImageDraw.Draw(panel)
    draw.text((32, 28), "///", font=font("Rajdhani-Bold.ttf", 28), fill=rgba(ACCENT["cyan"]))
    draw.text((92, 22), "NOW BUILDING", font=font("Rajdhani-Bold.ttf", 40), fill=(244, 248, 252, 255))
    rows = [
        ("ai", "AI and machine learning", ACCENT["cyan"]),
        ("auto", "Autonomous systems", ACCENT["violet"]),
        ("science", "Scientific computing", ACCENT["amber"]),
        ("stack", "Full-stack engineering", ACCENT["blue"]),
        ("drone", "Robotics and drones", ACCENT["magenta"]),
        ("shield", "Cybersecurity and cloud", ACCENT["cyan"]),
    ]
    top = 110
    row_h = 136
    label_font = font("Rajdhani-SemiBold.ttf", 32)
    for index, (kind, label, accent) in enumerate(rows):
        y = top + index * row_h
        row = glass_panel((width - 56, 118), 22, top=(20, 30, 44, 255), bottom=(12, 18, 30, 255), border=accent, border_alpha=140)
        paste(panel, row, (28, y))
        paste(panel, interest_icon(kind, accent), (48, y + 24))
        draw.text((140, y + 38), label, font=label_font, fill=(236, 242, 248, 255))
        draw.ellipse((width - 92, y + 46, width - 64, y + 74), outline=rgba(accent), width=3)
        if index % 2 == 0:
            draw.ellipse((width - 84, y + 54, width - 72, y + 66), fill=rgba(accent))
    return panel


def tech_stack(icons: dict[str, Image.Image]) -> Image.Image:
    width, height = 980, 980
    panel = glass_panel((width, height), 32, border=(150, 130, 230), border_alpha=180)
    draw = ImageDraw.Draw(panel)
    draw.text((32, 28), "///", font=font("Rajdhani-Bold.ttf", 28), fill=rgba(ACCENT["violet"]))
    draw.text((92, 22), "TECH STACK", font=font("Rajdhani-Bold.ttf", 40), fill=(244, 248, 252, 255))
    names = list(icons)
    cols = 2
    chip_w, chip_h = 448, 112
    label_font = font("Rajdhani-SemiBold.ttf", 32)
    for index, name in enumerate(names):
        col, row = index % cols, index // cols
        x = 32 + col * (chip_w + 20)
        y = 108 + row * (chip_h + 12)
        chip = glass_panel((chip_w, chip_h), 20, top=(18, 26, 40, 255), bottom=(12, 18, 30, 255), border=(90, 140, 170), border_alpha=120)
        paste(panel, chip, (x, y))
        glyph = icons[name].resize((64, 64), Image.Resampling.LANCZOS)
        paste(panel, glyph, (x + 22, y + 24))
        draw.text((x + 108, y + 36), name, font=label_font, fill=(236, 242, 248, 255))
    return panel


def social_button(label: str, kind: str) -> Image.Image:
    width, height = 420, 112
    button = glass_panel((width, height), 24, top=(16, 24, 36, 255), bottom=(10, 16, 26, 255), border=(120, 190, 210), border_alpha=170)
    icon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(icon)
    c = (232, 244, 250, 255)
    if kind == "portfolio":
        draw.ellipse((8, 8, 56, 56), outline=c, width=3)
        draw.arc((8, 20, 56, 44), 0, 360, fill=c, width=3)
        draw.line((32, 8, 32, 56), fill=c, width=3)
    elif kind == "linkedin":
        draw.rounded_rectangle((8, 8, 56, 56), 8, fill=(10, 102, 194, 255))
        draw.text((18, 10), "in", font=font("Rajdhani-Bold.ttf", 32), fill=(255, 255, 255, 255))
    elif kind == "github":
        draw.ellipse((14, 18, 50, 54), outline=c, width=3)
        draw.polygon([(18, 26), (24, 12), (32, 22)], fill=c)
        draw.polygon([(46, 26), (40, 12), (32, 22)], fill=c)
        draw.ellipse((24, 30, 30, 36), fill=c)
        draw.ellipse((34, 30, 40, 36), fill=c)
    else:
        draw.rounded_rectangle((8, 16, 56, 48), 6, outline=c, width=3)
        draw.line((8, 18, 32, 36), fill=c, width=3)
        draw.line((56, 18, 32, 36), fill=c, width=3)
    paste(button, icon, (22, 24))
    draw = ImageDraw.Draw(button)
    draw.text((104, 34), label, font=font("Rajdhani-SemiBold.ttf", 34), fill=(244, 248, 252, 255))
    draw_arrow(draw, 348, 56, ACCENT["cyan"], length=34)
    return button


def prepare_render(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    image = key_dark(image, 18)
    image = fade_top(image, 0.08)
    return image


def build_projects() -> None:
    folder = ASSETS / "projects"
    folder.mkdir(parents=True, exist_ok=True)
    neighborly = concept_illustration((238, 580, 419, 789))
    kynovar = concept_illustration((431, 580, 613, 789))
    soe = concept_illustration((624, 580, 807, 789))
    andy = prepare_render(DESIGN / "illustrations" / "andy8-drone.jpg")
    archai = prepare_render(DESIGN / "illustrations" / "archai-core.jpg")
    cards = [
        ("neighborly", "Neighborly", ["Local marketplace and", "community exchange."], ACCENT["violet"], "IN DEVELOPMENT", neighborly),
        ("kynovar", "Kynovar", ["AI-driven scientific", "discovery and physics."], ACCENT["cyan"], "RESEARCH", kynovar),
        ("soe", "SOE", ["Autonomous AI media", "clipping and processing."], ACCENT["amber"], "PROTOTYPE", soe),
        ("andy8", "Andy-8", ["Multi-drone coordination", "and mesh telemetry."], ACCENT["magenta"], "IN DEVELOPMENT", andy),
        ("archai", "ArchAI", ["Neural architecture search", "and AI research."], ACCENT["blue"], "RESEARCH", archai),
    ]
    for slug, title, lines, accent, status, art in cards:
        project_card(title, lines, accent, status, art).save(folder / f"{slug}.png")


def dim_cyan(frame: Image.Image, box: tuple[int, int, int, int]) -> None:
    """Darken only the glowing cyan pixels so a blink does not punch a hole in the artwork."""
    region = frame.crop(box)
    pixels = region.load()
    width, height = region.size
    for y in range(height):
        for x in range(width):
            red, green, blue = pixels[x, y]
            if blue > 150 and green > 140 and red < 150 and blue + green > red + 160:
                pixels[x, y] = (red // 6, green // 6, blue // 6)
    frame.paste(region, box)


def hero_frames(base: Image.Image) -> list[Image.Image]:
    frames = []
    for index in range(8):
        frame = base.convert("RGB").copy()
        pulse = Image.new("RGB", frame.size, (0, 0, 0))
        draw = ImageDraw.Draw(pulse)
        radius = 7 + int(6 * (0.5 + 0.5 * math.sin(index / 8 * math.tau)))
        for ring in range(radius, 0, -1):
            strength = int(110 * (ring / radius))
            draw.ellipse((644 - ring, 24 - ring, 644 + ring, 24 + ring), fill=(0, strength, int(strength * 0.6)))
        frame = ImageChops.add(frame, pulse)
        if index in (5, 6):
            dim_cyan(frame, (346, 260, 412, 300))
            dim_cyan(frame, (46, 274, 72, 294))
        frames.append(frame)
    return frames


def save_hero_gif(frames: list[Image.Image], path: Path) -> None:
    quantized = [frame.convert("P", palette=Image.Palette.ADAPTIVE, colors=96) for frame in frames]
    quantized[0].save(
        path,
        save_all=True,
        append_images=quantized[1:],
        duration=160,
        loop=0,
        optimize=True,
        disposal=2,
    )


def boot_gif(path: Path) -> None:
    width, height = 980, 64
    message = "GAD-OS  //  mission control linked  //  laboratory online"
    face = font("JetBrainsMono-Regular.ttf", 22)
    frames = []
    for index in range(8):
        image = glass_panel((width, height), 16, border=(40, 90, 104), border_alpha=160)
        draw = ImageDraw.Draw(image)
        draw.ellipse((22, 26, 36, 40), fill=rgba(ACCENT["cyan"] if index % 2 == 0 else (20, 60, 70)))
        draw.text((52, 18), message, font=face, fill=(214, 236, 232, 255))
        if index % 2 == 0:
            cursor_x = 52 + text_size(draw, message, face)[0] + 8
            draw.rectangle((cursor_x, 18, cursor_x + 12, 42), fill=rgba(ACCENT["cyan"]))
        frames.append(image.convert("RGB").convert("P", palette=Image.Palette.ADAPTIVE, colors=64))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=180, loop=0, optimize=True, disposal=2)


def build_hero() -> None:
    folder = ASSETS / "hero"
    folder.mkdir(parents=True, exist_ok=True)
    hero = crop_concept((216, 147, 1012, 526))
    hero.save(folder / "hero.png", optimize=True)
    frames = hero_frames(hero)
    save_hero_gif(frames, ASSETS / "animations" / "hero.gif")
    boot_gif(ASSETS / "animations" / "boot.gif")
    heading("ACTIVE PROJECTS", "RESEARCH  ·  PRODUCTS  ·  EXPERIMENTS").save(folder / "projects-heading.png")


def build_sections(icons: dict[str, Image.Image]) -> None:
    now_building().save(ASSETS / "projects" / "now-building.png")
    tech_stack(icons).save(ASSETS / "projects" / "tech-stack.png")
    heading("CONTRIBUTION TELEMETRY", "GITHUB ACTIVITY  ·  PAST 12 MONTHS").save(ASSETS / "telemetry" / "heading.png")
    heading("CONNECT", "LET'S BUILD SOMETHING BIG").save(ASSETS / "social" / "heading.png")
    for label, kind in (
        ("Portfolio", "portfolio"),
        ("LinkedIn", "linkedin"),
        ("GitHub", "github"),
        ("Email", "email"),
    ):
        social_button(label, kind).save(ASSETS / "social" / f"{label.lower()}.png")


def main() -> None:
    for folder in ("hero", "projects", "icons", "animations", "telemetry", "social"):
        (ASSETS / folder).mkdir(parents=True, exist_ok=True)
    if not CONCEPT.exists():
        raise SystemExit(f"missing concept artwork: {CONCEPT}")
    icons = tech_icons()
    save_icons(icons)
    build_hero()
    build_projects()
    build_sections(icons)
    print("assets written")


if __name__ == "__main__":
    main()
