#!/usr/bin/env python3
"""Compose GAD-OS v2 profile images from the shared laboratory artwork.

Scenes are generated artwork. Typography is set here so names stay accurate.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "design" / "v2"
FONTS = ROOT / "scripts" / "fonts"
OUT = ROOT / "assets"
BG = (13, 17, 23, 255)
W = 1280

CYAN = (103, 232, 249)
TEAL = (45, 212, 191)
VIOLET = (192, 132, 252)
AMBER = (251, 191, 36)
EMERALD = (52, 211, 153)
TEXT = (232, 238, 246, 255)
MUTED = (156, 176, 194, 255)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def rgba(color, alpha: int = 255):
    return (color[0], color[1], color[2], alpha)


def canvas(width: int, height: int) -> Image.Image:
    return Image.new("RGBA", (width, height), BG)


def text_width(draw: ImageDraw.ImageDraw, value: str, face) -> int:
    box = draw.textbbox((0, 0), value, font=face)
    return box[2] - box[0]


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


def load_gadi() -> Image.Image:
    return key_dark(Image.open(SRC / "gadi-mascot.jpg"))


def fit(image: Image.Image, max_w: int, max_h: int) -> Image.Image:
    scale = min(max_w / image.width, max_h / image.height)
    size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    return image.resize(size, Image.Resampling.LANCZOS)


def fade_mask(image: Image.Image, left: int = 70) -> Image.Image:
    image = image.convert("RGBA")
    width, height = image.size
    mask = image.getchannel("A")
    pixels = mask.load()
    for y in range(height):
        edge_y = 1.0
        if y < 18:
            edge_y = y / 18
        elif y > height - 19:
            edge_y = (height - 1 - y) / 18
        for x in range(width):
            edge_x = 1.0
            if x < left:
                edge_x = x / max(1, left)
            elif x > width - 16:
                edge_x = (width - 1 - x) / 16
            pixels[x, y] = int(pixels[x, y] * min(edge_x, edge_y))
    image.putalpha(mask)
    return image


def mark(draw: ImageDraw.ImageDraw, x: int, y: int, color, size: int = 16) -> None:
    draw.polygon(
        [(x + size / 2, y), (x + size, y + size), (x, y + size)],
        outline=rgba(color),
    )
    draw.ellipse((x + size / 2 - 2, y + 7, x + size / 2 + 2, y + 11), fill=rgba(color))


def header(title: str, aside: str, accent) -> Image.Image:
    image = canvas(W, 78)
    draw = ImageDraw.Draw(image)
    mark(draw, 28, 26, accent, 18)
    draw.text((58, 20), title, font=font("Rajdhani-Bold.ttf", 34), fill=TEXT)
    face = font("Rajdhani-Medium.ttf", 18)
    draw.text((W - 36 - text_width(draw, aside, face), 28), aside, font=face, fill=MUTED)
    draw.line((28, 66, W - 28, 66), fill=rgba(accent, 140), width=2)
    return image


def arrow(draw, x, y, color) -> None:
    draw.line((x, y, x + 26, y), fill=rgba(color), width=3)
    draw.polygon([(x + 16, y - 6), (x + 28, y), (x + 16, y + 6)], fill=rgba(color))


def project_banner(world: Path, title: str, district: str, lines: list[str], status: str, accent, gadi: Image.Image) -> Image.Image:
    image = canvas(W, 360)
    raw = Image.open(world).convert("RGBA")
    inset = 0.04
    raw = raw.crop(
        (
            int(raw.width * inset),
            int(raw.height * inset),
            int(raw.width * (1 - inset)),
            int(raw.height * (1 - inset)),
        )
    )
    art = fade_mask(raw, left=120)
    art = fit(art, 820, 330)
    image.alpha_composite(art, (W - art.width - 16, (360 - art.height) // 2))
    draw = ImageDraw.Draw(image)
    draw.text((40, 36), district.upper(), font=font("Rajdhani-SemiBold.ttf", 16), fill=rgba(accent))
    draw.text((40, 58), title, font=font("Rajdhani-Bold.ttf", 48), fill=TEXT)
    body = font("Rajdhani-Medium.ttf", 24)
    for index, line in enumerate(lines):
        draw.text((40, 122 + index * 30), line, font=body, fill=MUTED)
    pill = font("Rajdhani-SemiBold.ttf", 16)
    pill_w = text_width(draw, status, pill)
    draw.rounded_rectangle((40, 196, 78 + pill_w, 224), 12, outline=rgba(accent), width=2)
    draw.ellipse((50, 205, 62, 217), fill=rgba(accent))
    draw.text((70, 200), status, font=pill, fill=rgba(accent))
    draw.text((40, 292), "OPEN REPOSITORY", font=font("Rajdhani-Bold.ttf", 18), fill=rgba(accent))
    arrow(draw, 230, 302, accent)
    portrait = fit(gadi, 92, 92)
    image.alpha_composite(portrait, (300, 250))
    return image


def hero(gadi: Image.Image) -> Image.Image:
    source = Image.open(ROOT / "assets" / "hero" / "hero.png").convert("RGBA")
    source = source.resize((W, int(source.height * W / source.width)), Image.Resampling.LANCZOS)
    image = canvas(W, source.height)
    image.alpha_composite(source, (0, 0))
    shade = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shade_px = shade.load()
    for y in range(image.height):
        for x in range(780):
            if x < 640:
                alpha = 255
            else:
                alpha = int(255 * (1 - (x - 640) / 140))
            shade_px[x, y] = (8, 12, 18, alpha)
    image.alpha_composite(shade)
    # Paint out the original v1.0 label and its status dot. The fill matches the header bar.
    pixels = image.load()
    fill = pixels[1120, 8]
    for y in range(8, 68):
        for x in range(984, image.width - 8):
            edge = min(y - 8, 68 - y, x - 984, 10)
            if edge < 6:
                base = pixels[x, y]
                t = edge / 6
                pixels[x, y] = tuple(int(base[i] * (1 - t) + fill[i] * t) for i in range(4))
            else:
                pixels[x, y] = fill
    draw = ImageDraw.Draw(image)
    draw.text((40, 36), "GAD-OS  //  LIVING LABORATORY  v2.0", font=font("Rajdhani-SemiBold.ttf", 18), fill=rgba(CYAN))
    draw.text((40, 68), "IMANI GAD", font=font("Rajdhani-Bold.ttf", 68), fill=TEXT)
    draw.text(
        (40, 148),
        "Software Engineer  ·  AI Systems Builder  ·  Creative Technologist",
        font=font("Rajdhani-Medium.ttf", 20),
        fill=rgba(CYAN),
    )
    statement = font("Rajdhani-Medium.ttf", 24)
    lines = [
        "I build intelligent systems, experiment with",
        "emerging technologies, and turn ambitious",
        "ideas into working software.",
    ]
    for index, line in enumerate(lines):
        draw.text((40, 196 + index * 30), line, font=statement, fill=TEXT)
    draw.text(
        (40, 310),
        "Nothing is as permanent as a temporary solution that works.",
        font=font("Rajdhani-Medium.ttf", 16),
        fill=MUTED,
    )
    portrait = fit(gadi, 150, 150)
    image.alpha_composite(portrait, (500, image.height - 180))
    draw.text((500, image.height - 36), "GADI  //  COMPANION", font=font("Rajdhani-SemiBold.ttf", 14), fill=rgba(CYAN))
    return image


def gadi_loop(gadi: Image.Image, path: Path) -> None:
    frames = []
    for index in range(8):
        frame = canvas(W, 150)
        bob = int(round(math.sin(index / 8 * math.tau) * 6))
        sprite = gadi.copy()
        if index in (5, 6):
            pixels = sprite.load()
            for y in range(sprite.height):
                for x in range(sprite.width):
                    red, green, blue, alpha = pixels[x, y]
                    if blue > 160 and green > 140 and red < 120 and alpha > 40:
                        pixels[x, y] = (red // 5, green // 5, blue // 5, alpha)
        fitted = fit(sprite, 120, 120)
        frame.alpha_composite(fitted, (36, 16 + bob))
        draw = ImageDraw.Draw(frame)
        draw.text((180, 36), "GADI  //  SYSTEMS NOMINAL", font=font("Rajdhani-Bold.ttf", 28), fill=TEXT)
        draw.text(
            (180, 78),
            "Companion unit online. The laboratory is open.",
            font=font("Rajdhani-Medium.ttf", 22),
            fill=MUTED,
        )
        frames.append(frame.convert("RGB").convert("P", palette=Image.Palette.ADAPTIVE, colors=48))
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=160,
        loop=0,
        optimize=True,
        disposal=2,
    )


def beyond(gadi: Image.Image) -> Image.Image:
    image = canvas(W, 560)
    art = fade_mask(Image.open(SRC / "beyond-journal.jpg").convert("RGBA"), left=40)
    art = fit(art, 700, 520)
    image.alpha_composite(art, (W - art.width + 20, 20))
    shade = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).rectangle((0, 0, 760, 560), fill=(13, 17, 23, 210))
    image.alpha_composite(shade)
    draw = ImageDraw.Draw(image)
    draw.text((40, 28), "MISSION RECORD  //  BEYOND THE CODE", font=font("Rajdhani-SemiBold.ttf", 16), fill=rgba(AMBER))
    facts = [
        "Computer science and mathematics at Kennesaw State University.",
        "Research in artificial intelligence, simulation, and neural architecture search.",
        "Software engineering across full-stack products and developer tools.",
        "A working focus on cybersecurity and enterprise systems.",
        "Hackathon builder. NestAI, a public secure-code study, came out of that work.",
        "Most interested in ambitious products that have to actually run.",
    ]
    body = font("Rajdhani-Medium.ttf", 22)
    for index, line in enumerate(facts):
        draw.ellipse((44, 78 + index * 52, 54, 88 + index * 52), fill=rgba(CYAN))
        draw.text((68, 68 + index * 52), line, font=body, fill=TEXT)
    draw.text(
        (40, 400),
        "Engineering philosophy",
        font=font("Rajdhani-SemiBold.ttf", 16),
        fill=rgba(CYAN),
    )
    draw.text(
        (40, 426),
        "Nothing is as permanent as a temporary solution that works.",
        font=font("Rajdhani-Medium.ttf", 22),
        fill=TEXT,
    )
    image.alpha_composite(fit(gadi, 110, 110), (40, 450))
    return image


def arsenal() -> Image.Image:
    image = canvas(W, 860)
    bay = fade_mask(Image.open(SRC / "arsenal-bay.jpg").convert("RGBA"), left=20)
    bay = fit(bay, W - 80, 240)
    image.alpha_composite(bay, ((W - bay.width) // 2, 16))
    groups = [
        ("AI & machine learning", ["PyTorch"], VIOLET),
        ("Languages", ["Python", "TypeScript", "JavaScript"], CYAN),
        ("Frontend", ["React", "Next.js"], TEAL),
        ("Backend", ["FastAPI", "NestJS"], AMBER),
        ("Databases", ["PostgreSQL", "Redis"], CYAN),
        ("Cloud & infrastructure", ["Docker", "AWS", "GitHub Actions"], VIOLET),
        ("Cybersecurity & enterprise", ["ServiceNow"], EMERALD),
    ]
    draw = ImageDraw.Draw(image)
    y = 270
    label_face = font("Rajdhani-SemiBold.ttf", 18)
    name_face = font("Rajdhani-SemiBold.ttf", 20)
    for label, names, accent in groups:
        draw.text((40, y + 10), label.upper(), font=label_face, fill=rgba(accent))
        x = 340
        for name in names:
            icon_path = OUT / "icons" / f"{name.lower().replace('.', '').replace(' ', '-')}.png"
            chip_w = 36 + text_width(draw, name, name_face) + (52 if icon_path.exists() else 16)
            draw.rounded_rectangle((x, y, x + chip_w, y + 44), 10, fill=(18, 26, 36, 255), outline=rgba(accent, 160), width=2)
            if icon_path.exists():
                icon = Image.open(icon_path).convert("RGBA").resize((28, 28), Image.Resampling.LANCZOS)
                image.alpha_composite(icon, (x + 8, y + 8))
                draw.text((x + 42, y + 10), name, font=name_face, fill=TEXT)
            else:
                draw.text((x + 12, y + 10), name, font=name_face, fill=TEXT)
            x += chip_w + 12
        y += 72
    return image


def connect_button(label: str, accent) -> Image.Image:
    image = canvas(300, 84)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, 296, 80), 16, fill=(16, 24, 34, 255), outline=rgba(accent, 180), width=2)
    draw.text((20, 26), label, font=font("Rajdhani-SemiBold.ttf", 24), fill=TEXT)
    arrow(draw, 246, 42, accent)
    return image


def connect_intro(gadi: Image.Image) -> Image.Image:
    image = canvas(W, 160)
    image.alpha_composite(fit(gadi, 130, 130), (36, 16))
    draw = ImageDraw.Draw(image)
    draw.text((190, 40), "THE DOOR IS OPEN", font=font("Rajdhani-Bold.ttf", 32), fill=TEXT)
    draw.text((190, 86), "Portfolio, LinkedIn, GitHub, and email. GADI will walk you out.", font=font("Rajdhani-Medium.ttf", 20), fill=MUTED)
    return image


def main() -> None:
    gadi = load_gadi()
    (OUT / "animations").mkdir(parents=True, exist_ok=True)
    (OUT / "hero").mkdir(parents=True, exist_ok=True)
    (OUT / "projects").mkdir(parents=True, exist_ok=True)
    (OUT / "social").mkdir(parents=True, exist_ok=True)
    hero(gadi).save(OUT / "hero" / "hero-v2.png", optimize=True)
    gadi_loop(gadi, OUT / "animations" / "gadi.gif")
    header("PROJECT UNIVERSE", "FIVE DESTINATIONS  ·  ONE LABORATORY", CYAN).save(OUT / "hero" / "projects-heading.png")
    worlds = [
        ("neighborly", "world-neighborly.jpg", "Neighborly", "Community District", ["A local marketplace and", "community exchange."], "IN DEVELOPMENT", EMERALD),
        ("kynovar", "world-kynovar.jpg", "Kynovar", "Scientific Discovery Laboratory", ["AI-driven physics research", "and scientific discovery."], "RESEARCH", CYAN),
        ("soe", "world-soe.jpg", "SOE", "Autonomous Media Factory", ["AI media clipping and", "content processing."], "PROTOTYPE", AMBER),
        ("andy8", "world-andy8.jpg", "Andy-8", "Autonomous Drone Hangar", ["Multi-drone coordination", "and mesh telemetry."], "IN DEVELOPMENT", CYAN),
        ("archai", "world-archai.jpg", "ArchAI", "Neural Architecture Foundry", ["Automated neural architecture", "search and AI research."], "RESEARCH", VIOLET),
    ]
    for slug, filename, title, district, lines, status, accent in worlds:
        project_banner(SRC / filename, title, district, lines, status, accent, gadi).save(OUT / "projects" / f"{slug}.png", optimize=True)
    header("BEYOND THE CODE", "MISSION RECORD  ·  NOT A RESUME", AMBER).save(OUT / "projects" / "beyond-heading.png")
    beyond(gadi).save(OUT / "projects" / "beyond.png", optimize=True)
    header("TECHNOLOGY ARSENAL", "TOOLS IN ACTIVE USE", VIOLET).save(OUT / "projects" / "arsenal-heading.png")
    arsenal().save(OUT / "projects" / "arsenal.png", optimize=True)
    header("THE CITY OF PROGRESS", "REAL GITHUB ACTIVITY  ·  PAST 12 MONTHS", CYAN).save(OUT / "telemetry" / "heading.png")
    header("CONNECT", "LET'S BUILD SOMETHING BIG", TEAL).save(OUT / "social" / "heading.png")
    connect_intro(gadi).save(OUT / "social" / "intro.png", optimize=True)
    for label, accent in (("Portfolio", CYAN), ("LinkedIn", TEAL), ("GitHub", VIOLET), ("Email", AMBER)):
        connect_button(label, accent).save(OUT / "social" / f"{label.lower()}.png", optimize=True)
    print("universe composed")


if __name__ == "__main__":
    main()
