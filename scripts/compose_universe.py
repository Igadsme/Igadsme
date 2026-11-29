#!/usr/bin/env python3
"""Compose GAD-OS v3 profile images from the shared laboratory artwork.

Scenes stay the existing cinematic plates. Typography, the emblem, and the
compact frames are set here so names and claims stay accurate.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "design" / "v2"
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets"
BRAND = OUT / "brand"
BG = (13, 17, 23, 255)
W = 1280

CYAN = (103, 232, 249)
TEAL = (45, 212, 191)
VIOLET = (192, 132, 252)
AMBER = (251, 191, 36)
EMERALD = (52, 211, 153)
TEXT = (232, 238, 246, 255)
MUTED = (176, 194, 210, 255)
DEFAULT_MESSAGE = "Systems nominal. Curiosity unrestricted."


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def rgba(color, alpha: int = 255):
    return (color[0], color[1], color[2], alpha)


def canvas(width: int, height: int) -> Image.Image:
    return Image.new("RGBA", (width, height), BG)


def text_width(draw: ImageDraw.ImageDraw, value: str, face) -> int:
    box = draw.textbbox((0, 0), value, font=face)
    return box[2] - box[0]


def save_png(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(path, "PNG", optimize=True)


def key_dark(image: Image.Image, threshold: int = 28) -> Image.Image:
    image = image.convert("RGBA")
    pixels = image.load()
    width, height = image.size
    for y in range(height):
        for x in range(width):
            red, green, blue, alpha = pixels[x, y]
            peak = max(red, green, blue)
            if peak <= threshold:
                pixels[x, y] = (red, green, blue, 0)
            elif peak < threshold + 36:
                fade = int(255 * (peak - threshold) / 36)
                pixels[x, y] = (red, green, blue, min(alpha, fade))
    return image


def fit(image: Image.Image, max_w: int, max_h: int) -> Image.Image:
    scale = min(max_w / image.width, max_h / image.height)
    size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    return image.resize(size, Image.Resampling.LANCZOS)


def cover(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = max(width / image.width, height / image.height)
    resized = image.resize((max(1, int(image.width * scale)), max(1, int(image.height * scale))), Image.Resampling.LANCZOS)
    left = max(0, (resized.width - width) // 2)
    top = max(0, (resized.height - height) // 2)
    return resized.crop((left, top, left + width, top + height))


def fade_mask(image: Image.Image, left: int = 70) -> Image.Image:
    image = image.convert("RGBA")
    width, height = image.size
    mask = image.getchannel("A")
    pixels = mask.load()
    for y in range(height):
        edge_y = 1.0
        if y < 16:
            edge_y = y / 16
        elif y > height - 17:
            edge_y = (height - 1 - y) / 16
        for x in range(width):
            edge_x = 1.0
            if x < left:
                edge_x = x / max(1, left)
            elif x > width - 14:
                edge_x = (width - 1 - x) / 14
            pixels[x, y] = int(pixels[x, y] * min(edge_x, edge_y))
    image.putalpha(mask)
    return image


def hex_points(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    points = []
    for index in range(6):
        angle = math.radians(-90 + index * 60)
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def draw_emblem(draw: ImageDraw.ImageDraw, cx: float, cy: float, radius: float, color, width: int | None = None) -> None:
    """Original GAD-OS mark: a hexagon, an inner ring, one bearing spoke, and a diamond core.

    Nothing in the mark meets in the shape of a letter.
    """
    stroke = width or max(2, int(radius / 7))
    points = hex_points(cx, cy, radius)
    draw.line(points + [points[0]], fill=rgba(color), width=stroke, joint="curve")
    ring = radius * 0.46
    draw.ellipse((cx - ring, cy - ring, cx + ring, cy + ring), outline=rgba(color), width=stroke)
    angle = math.radians(-55)
    draw.line(
        [(cx, cy), (cx + math.cos(angle) * ring, cy + math.sin(angle) * ring)],
        fill=rgba(color),
        width=stroke,
    )
    core = radius * 0.12
    draw.polygon(
        [(cx, cy - core), (cx + core, cy), (cx, cy + core), (cx - core, cy)],
        fill=rgba(color),
    )


def write_brand_files() -> None:
    BRAND.mkdir(parents=True, exist_ok=True)

    def svg(stroke: str, fill: str) -> str:
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img">
<title>GAD-OS emblem</title>
<g fill="none" stroke="{stroke}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
<path d="M32 6 L54 19 L54 45 L32 58 L10 45 L10 19 Z"/>
<circle cx="32" cy="32" r="12"/>
<path d="M32 32 L39 27"/>
</g>
<polygon points="32,28 36,32 32,36 28,32" fill="{fill}"/>
</svg>
"""

    (BRAND / "emblem.svg").write_text(svg("#67e8f9", "#67e8f9"))
    (BRAND / "emblem-mono.svg").write_text(svg("#e8eef6", "#e8eef6"))
    (BRAND / "wordmark.svg").write_text(
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 64" role="img">
<title>GAD-OS</title>
<g fill="none" stroke="#67e8f9" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">
<path d="M32 6 L54 19 L54 45 L32 58 L10 45 L10 19 Z"/>
<circle cx="32" cy="32" r="12"/>
<path d="M32 32 L39 27"/>
</g>
<polygon points="32,28 36,32 32,36 28,32" fill="#67e8f9"/>
<text x="72" y="42" fill="#e8eef6" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="28" font-weight="700">GAD-OS</text>
</svg>
"""
    )
    icon = canvas(64, 64)
    draw_emblem(ImageDraw.Draw(icon), 32, 32, 24, CYAN, 3)
    save_png(icon, BRAND / "emblem-icon.png")

    lit = canvas(256, 256)
    glow = Image.new("RGBA", lit.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse((48, 48, 208, 208), fill=(103, 232, 249, 48))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    lit.alpha_composite(glow)
    draw = ImageDraw.Draw(lit)
    draw_emblem(draw, 132, 136, 78, (18, 42, 52), 14)
    draw_emblem(draw, 124, 124, 78, (210, 250, 255), 8)
    draw_emblem(draw, 128, 128, 78, CYAN, 10)
    save_png(lit, BRAND / "emblem-lit.png")

    word = canvas(420, 96)
    draw = ImageDraw.Draw(word)
    draw_emblem(draw, 48, 48, 30, CYAN, 4)
    draw.text((92, 22), "GAD-OS", font=font("Rajdhani-Bold.ttf", 48), fill=TEXT)
    save_png(word, BRAND / "wordmark.png")


def load_gadi() -> Image.Image:
    gadi = key_dark(Image.open(SRC / "gadi-mascot.jpg"))
    alpha = gadi.getchannel("A")
    bbox = alpha.getbbox()
    if not bbox:
        return gadi
    pixels = gadi.load()
    hits = []
    for y in range(gadi.height // 2, gadi.height):
        for x in range(gadi.width):
            red, green, blue, alpha = pixels[x, y]
            if alpha > 80 and blue > 150 and green > 130 and red < 150:
                hits.append((x, y))
    if hits:
        cx = sum(point[0] for point in hits) / len(hits)
        cy = sum(point[1] for point in hits) / len(hits)
    else:
        x0, y0, x1, y1 = bbox
        cx = (x0 + x1) / 2
        cy = y0 + (y1 - y0) * 0.62
    radius = max(28, (bbox[2] - bbox[0]) * 0.075)
    plate = Image.new("RGBA", gadi.size, (0, 0, 0, 0))
    plate_draw = ImageDraw.Draw(plate)
    plate_draw.ellipse((cx - radius, cy - radius * 0.85, cx + radius, cy + radius * 0.85), fill=(24, 28, 34, 235))
    draw_emblem(plate_draw, cx, cy, radius * 0.82, CYAN, max(3, int(radius / 8)))
    gadi.alpha_composite(plate)
    return gadi


def gadi_message() -> str:
    path = OUT / "telemetry" / "feed.json"
    if path.exists():
        try:
            value = json.loads(path.read_text()).get("gadi")
            if isinstance(value, str) and value.strip():
                return value.strip()
        except json.JSONDecodeError:
            pass
    return DEFAULT_MESSAGE


def header(title: str, aside: str, accent, height: int = 56) -> Image.Image:
    image = canvas(W, height)
    draw = ImageDraw.Draw(image)
    draw_emblem(draw, 36, height / 2 - 2, 12, accent, 2)
    draw.text((58, 12), title, font=font("Rajdhani-Bold.ttf", 28), fill=TEXT)
    face = font("Rajdhani-Medium.ttf", 16)
    draw.text((W - 28 - text_width(draw, aside, face), 18), aside, font=face, fill=MUTED)
    return image


def arrow(draw, x, y, color) -> None:
    draw.line((x, y, x + 22, y), fill=rgba(color), width=3)
    draw.polygon([(x + 14, y - 5), (x + 24, y), (x + 14, y + 5)], fill=rgba(color))


def shade_left(image: Image.Image, solid: int, fade: int) -> None:
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    pixels = layer.load()
    for y in range(image.height):
        for x in range(min(image.width, fade)):
            alpha = 255 if x < solid else int(255 * (1 - (x - solid) / max(1, fade - solid)))
            pixels[x, y] = (8, 12, 18, alpha)
    image.alpha_composite(layer)


def project_card(world: Path, title: str, district: str, lines: list[str], status: str, accent, gadi: Image.Image) -> Image.Image:
    width, height = 720, 340
    image = canvas(width, height)
    art = fade_mask(cover(Image.open(world).convert("RGBA"), 430, 320), left=90)
    image.alpha_composite(art, (width - 420, 10))
    shade_left(image, 300, 430)
    draw = ImageDraw.Draw(image)
    draw_emblem(draw, 36, 36, 11, accent, 2)
    draw.text((56, 24), district.upper(), font=font("Rajdhani-SemiBold.ttf", 15), fill=rgba(accent))
    draw.text((28, 58), title, font=font("Rajdhani-Bold.ttf", 44), fill=TEXT)
    body = font("Rajdhani-Medium.ttf", 20)
    for index, line in enumerate(lines):
        draw.text((28, 116 + index * 26), line, font=body, fill=MUTED)
    pill = font("Rajdhani-SemiBold.ttf", 15)
    pill_w = text_width(draw, status, pill)
    draw.rounded_rectangle((28, 184, 64 + pill_w, 212), 12, outline=rgba(accent), width=2)
    draw.ellipse((38, 193, 50, 205), fill=rgba(accent))
    draw.text((56, 188), status, font=pill, fill=rgba(accent))
    draw.text((28, 292), "OPEN REPOSITORY", font=font("Rajdhani-Bold.ttf", 16), fill=rgba(accent))
    arrow(draw, 196, 300, accent)
    image.alpha_composite(fit(gadi, 72, 72), (250, 250))
    return image


def archai_banner(gadi: Image.Image) -> Image.Image:
    image = canvas(W, 280)
    art = fade_mask(cover(Image.open(SRC / "world-archai.jpg").convert("RGBA"), 760, 260), left=110)
    image.alpha_composite(art, (W - 750, 10))
    shade_left(image, 520, 700)
    draw = ImageDraw.Draw(image)
    draw_emblem(draw, 40, 40, 13, VIOLET, 2)
    draw.text((64, 26), "NEURAL ARCHITECTURE FOUNDRY  ·  FEATURED RESEARCH", font=font("Rajdhani-SemiBold.ttf", 16), fill=rgba(VIOLET))
    draw.text((36, 64), "ArchAI", font=font("Rajdhani-Bold.ttf", 52), fill=TEXT)
    draw.text((36, 132), "Constrained neural architecture search.", font=font("Rajdhani-Medium.ttf", 24), fill=MUTED)
    draw.text((36, 164), "A research platform. No unpublished benchmarks.", font=font("Rajdhani-Medium.ttf", 20), fill=MUTED)
    pill = font("Rajdhani-SemiBold.ttf", 16)
    draw.rounded_rectangle((36, 210, 168, 240), 12, outline=rgba(VIOLET), width=2)
    draw.ellipse((48, 220, 60, 232), fill=rgba(VIOLET))
    draw.text((68, 214), "RESEARCH", font=pill, fill=rgba(VIOLET))
    draw.text((196, 214), "OPEN REPOSITORY", font=font("Rajdhani-Bold.ttf", 16), fill=rgba(VIOLET))
    arrow(draw, 380, 226, VIOLET)
    image.alpha_composite(fit(gadi, 78, 78), (430, 186))
    return image


def hero(gadi: Image.Image) -> Image.Image:
    source = Image.open(ROOT / "assets" / "hero" / "hero.png").convert("RGBA")
    source = source.resize((W, int(source.height * W / source.width)), Image.Resampling.LANCZOS)
    image = canvas(W, source.height)
    image.alpha_composite(source, (0, 0))
    shade_left(image, 620, 760)
    pixels = image.load()
    fill = pixels[1120, 8]
    for y in range(8, 68):
        for x in range(984, image.width - 8):
            edge = min(y - 8, 68 - y, x - 984, 10)
            if edge < 6:
                base = pixels[x, y]
                blend = edge / 6
                pixels[x, y] = tuple(int(base[i] * (1 - blend) + fill[i] * blend) for i in range(4))
            else:
                pixels[x, y] = fill
    draw = ImageDraw.Draw(image)
    draw_emblem(draw, 48, 46, 14, CYAN, 2)
    draw.text((72, 34), "GAD-OS   //   LIVING LABORATORY   v3.0", font=font("Rajdhani-SemiBold.ttf", 18), fill=rgba(CYAN))
    draw.text((40, 72), "IMANI GAD", font=font("Rajdhani-Bold.ttf", 64), fill=TEXT)
    draw.text(
        (40, 148),
        "Software Engineer   ·   AI Systems Builder   ·   Creative Technologist",
        font=font("Rajdhani-Medium.ttf", 18),
        fill=rgba(CYAN),
    )
    statement = font("Rajdhani-Medium.ttf", 24)
    lines = [
        "I build intelligent systems, explore emerging",
        "technologies, and turn ambitious ideas",
        "into working software.",
    ]
    for index, line in enumerate(lines):
        draw.text((40, 190 + index * 32), line, font=statement, fill=TEXT)
    draw.text(
        (40, 304),
        "Nothing is as permanent as a temporary solution that works.",
        font=font("Rajdhani-Medium.ttf", 16),
        fill=MUTED,
    )
    image.alpha_composite(fit(gadi, 148, 148), (500, image.height - 176))
    draw.text((500, image.height - 32), "GADI  //  COMPANION", font=font("Rajdhani-SemiBold.ttf", 14), fill=rgba(CYAN))
    return image


def gadi_loop(gadi: Image.Image, path: Path, message: str) -> None:
    frames = []
    for index in range(8):
        frame = canvas(W, 112)
        bob = int(round(math.sin(index / 8 * math.tau) * 4))
        sprite = gadi.copy()
        if index in (5, 6):
            pixels = sprite.load()
            for y in range(sprite.height):
                for x in range(sprite.width):
                    red, green, blue, alpha = pixels[x, y]
                    if blue > 160 and green > 140 and red < 120 and alpha > 40:
                        pixels[x, y] = (red // 5, green // 5, blue // 5, alpha)
        frame.alpha_composite(fit(sprite, 92, 92), (28, 10 + bob))
        draw = ImageDraw.Draw(frame)
        draw_emblem(draw, 148, 36, 10, CYAN, 2)
        draw.text((168, 22), "GADI", font=font("Rajdhani-Bold.ttf", 26), fill=TEXT)
        draw.text((168, 58), message, font=font("Rajdhani-Medium.ttf", 22), fill=MUTED)
        frames.append(frame.convert("RGB").convert("P", palette=Image.Palette.ADAPTIVE, colors=48))
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=180, loop=0, optimize=True, disposal=2)


def identity(gadi: Image.Image) -> Image.Image:
    width, height = 720, 540
    image = canvas(width, height)
    art = fade_mask(cover(Image.open(SRC / "beyond-journal.jpg").convert("RGBA"), 300, 200), left=40)
    image.alpha_composite(art, (400, 16))
    draw = ImageDraw.Draw(image)
    draw_emblem(draw, 28, 28, 10, AMBER, 2)
    draw.text((46, 16), "BEYOND THE CODE", font=font("Rajdhani-Bold.ttf", 22), fill=TEXT)
    draw.text((24, 52), "B.S. Computer Science, in progress", font=font("Rajdhani-SemiBold.ttf", 20), fill=TEXT)
    draw.text((24, 78), "Kennesaw State University", font=font("Rajdhani-Medium.ttf", 18), fill=rgba(AMBER))
    draw.text((24, 102), "Mathematics minor. Applied AI is a focus.", font=font("Rajdhani-Medium.ttf", 16), fill=MUTED)
    facts = [
        "Backend systems, cloud tools, and security workflows.",
        "Applied AI research: Kynovar and ArchAI.",
        "Cybersecurity and enterprise systems.",
        "Autonomous systems: the ANDY-8 drone mesh.",
        "NestAI placed 2nd at the KSU AI Club Fall 2025",
        "hackathon, secure-code track, per that repository.",
        "IEEE Computer Society, SHPE, KSU AI Club, ColorStack.",
    ]
    body = font("Rajdhani-Medium.ttf", 17)
    for index, line in enumerate(facts):
        draw.ellipse((28, 148 + index * 36, 36, 156 + index * 36), fill=rgba(CYAN))
        draw.text((46, 138 + index * 36), line, font=body, fill=TEXT)
    draw.text((24, 404), "Engineering philosophy", font=font("Rajdhani-SemiBold.ttf", 15), fill=rgba(CYAN))
    draw.text((24, 426), "Nothing is as permanent as a temporary", font=font("Rajdhani-Medium.ttf", 18), fill=TEXT)
    draw.text((24, 450), "solution that works.", font=font("Rajdhani-Medium.ttf", 18), fill=TEXT)
    image.alpha_composite(fit(gadi, 78, 78), (620, 450))
    return image


def arsenal() -> Image.Image:
    width, height = 720, 540
    image = canvas(width, height)
    bay = fade_mask(cover(Image.open(SRC / "arsenal-bay.jpg").convert("RGBA"), 680, 120), left=16)
    image.alpha_composite(bay, (20, 48))
    draw = ImageDraw.Draw(image)
    draw_emblem(draw, 28, 26, 10, VIOLET, 2)
    draw.text((46, 12), "TECHNOLOGY ARSENAL", font=font("Rajdhani-Bold.ttf", 22), fill=TEXT)
    groups = [
        ("AI & machine learning", ["PyTorch"], VIOLET),
        ("Languages", ["Python", "TypeScript", "JavaScript"], CYAN),
        ("Frontend", ["React", "Next.js"], TEAL),
        ("Backend", ["FastAPI", "NestJS"], AMBER),
        ("Databases", ["PostgreSQL", "Redis"], CYAN),
        ("Cloud & infrastructure", ["Docker", "AWS", "GitHub Actions"], VIOLET),
        ("Cybersecurity & enterprise", ["ServiceNow"], EMERALD),
    ]
    label_face = font("Rajdhani-SemiBold.ttf", 13)
    name_face = font("Rajdhani-SemiBold.ttf", 16)
    y = 180
    for label, names, accent in groups:
        draw.text((24, y + 6), label.upper(), font=label_face, fill=rgba(accent))
        x = 210
        for name in names:
            icon_path = OUT / "icons" / f"{name.lower().replace('.', '').replace(' ', '-')}.png"
            chip_w = 28 + text_width(draw, name, name_face) + (36 if icon_path.exists() else 8)
            if x + chip_w > width - 16:
                y += 36
                x = 210
            draw.rounded_rectangle((x, y, x + chip_w, y + 32), 8, fill=(18, 26, 36, 255), outline=rgba(accent, 170), width=1)
            if icon_path.exists():
                icon = Image.open(icon_path).convert("RGBA").resize((20, 20), Image.Resampling.LANCZOS)
                image.alpha_composite(icon, (x + 6, y + 6))
                draw.text((x + 30, y + 6), name, font=name_face, fill=TEXT)
            else:
                draw.text((x + 8, y + 6), name, font=name_face, fill=TEXT)
            x += chip_w + 8
        y += 46
    return image


def connect_button(label: str, accent) -> Image.Image:
    image = canvas(280, 64)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((2, 2, 278, 62), 14, fill=(16, 24, 34, 255), outline=rgba(accent, 180), width=2)
    draw_emblem(draw, 28, 32, 10, accent, 2)
    draw.text((48, 18), label, font=font("Rajdhani-SemiBold.ttf", 22), fill=TEXT)
    arrow(draw, 230, 32, accent)
    return image


def compose_all(status_only: bool) -> None:
    write_brand_files()
    gadi = load_gadi()
    message = gadi_message()
    stamp = OUT / "animations" / "gadi-message.txt"
    gif = OUT / "animations" / "gadi.gif"
    if status_only and stamp.exists() and stamp.read_text().strip() == message and gif.exists():
        print("gadi status unchanged")
        return
    gadi_loop(gadi, gif, message)
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(message + "\n")
    if status_only:
        print("gadi status refreshed")
        return
    save_png(hero(gadi), OUT / "hero" / "hero-v3.png")
    save_png(header("PROJECT UNIVERSE", "FIVE DESTINATIONS  ·  ONE LABORATORY", CYAN), OUT / "hero" / "projects-heading.png")
    cards = [
        ("neighborly", "world-neighborly.jpg", "Neighborly", "Community District", ["A neighborhood marketplace", "for buying, borrowing, and help."], "IN DEVELOPMENT", EMERALD),
        ("kynovar", "world-kynovar.jpg", "Kynovar", "Scientific Discovery Lab", ["Physical-law discovery in", "simulated universes."], "RESEARCH", CYAN),
        ("soe", "world-soe.jpg", "SOE", "Autonomous Media Factory", ["Authorization-first clipping.", "A local prototype."], "PROTOTYPE", AMBER),
        ("andy8", "world-andy8.jpg", "Andy-8", "Autonomous Drone Hangar", ["Unified drone mesh: routing,", "firmware, and telemetry."], "IN DEVELOPMENT", CYAN),
    ]
    for slug, filename, title, district, lines, status, accent in cards:
        save_png(project_card(SRC / filename, title, district, lines, status, accent, gadi), OUT / "projects" / f"{slug}.png")
    save_png(archai_banner(gadi), OUT / "projects" / "archai.png")
    save_png(identity(gadi), OUT / "projects" / "beyond.png")
    save_png(arsenal(), OUT / "projects" / "arsenal.png")
    save_png(header("THE CITY OF PROGRESS", "ONE BUILDING PER DAY  ·  REAL GITHUB DATA", CYAN), OUT / "telemetry" / "heading.png")
    save_png(header("LIVE ENGINEERING FEED", "PUBLIC GITHUB  ·  REFRESHED WITH THE CITY", TEAL), OUT / "telemetry" / "feed-heading.png")
    save_png(header("CONNECT", "PORTFOLIO  ·  LINKEDIN  ·  GITHUB  ·  EMAIL", TEAL), OUT / "social" / "heading.png")
    for label, accent in (("Portfolio", CYAN), ("LinkedIn", TEAL), ("GitHub", VIOLET), ("Email", AMBER)):
        save_png(connect_button(label, accent), OUT / "social" / f"{label.lower()}.png")
    print("universe composed")


if __name__ == "__main__":
    compose_all(status_only="--status-only" in sys.argv)
