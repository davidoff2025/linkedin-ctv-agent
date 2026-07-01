from __future__ import annotations

import base64
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFont

from app.storage.models import ScoredTopic
from app.utils.text_utils import stable_hash


def generate_image(
    prompt: str,
    topic: ScoredTopic,
    images_dir: Path,
    api_key: str,
    mock: bool = False,
) -> Path:
    images_dir.mkdir(parents=True, exist_ok=True)
    stem = stable_hash(topic.article.title)[:12]

    if mock or not api_key:
        path = images_dir / f"{stem}.png"
        _mock_png(topic.article.title, path)
        return path

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-image-1",
        "prompt": prompt,
        "size": "1024x1024",
    }
    with httpx.Client(timeout=120) as client:
        response = client.post(
            "https://api.openai.com/v1/images/generations",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
    image_b64 = response.json()["data"][0]["b64_json"]
    path = images_dir / f"{stem}.png"
    path.write_bytes(base64.b64decode(image_b64))
    return path


def _mock_png(title: str, path: Path) -> None:
    image = Image.new("RGB", (1400, 900), "#e9f7ff")
    draw = ImageDraw.Draw(image)
    font = _font

    for y in range(900):
        blue = int(255 - y * 0.05)
        draw.line([(0, y), (1400, y)], fill=(232, 247, blue))

    draw.ellipse((1200, 26, 1295, 121), fill="#ffffff")
    draw.ellipse((45, 78, 155, 188), fill="#ffffff")
    draw.ellipse((110, 112, 190, 192), fill="#ffffff")

    _center(draw, "CTV MONETIZATION: THE REAL GAP", 700, 40, font(48, bold=True), "#17345c")
    _center(
        draw,
        "More distribution does not automatically create more advertising value",
        700,
        98,
        font(25, bold=True),
        "#6f43b6",
    )

    draw.polygon([(0, 690), (170, 590), (330, 620), (430, 705), (430, 900), (0, 900)], "#657487")
    draw.polygon(
        [(970, 700), (1120, 585), (1265, 600), (1400, 690), (1400, 900), (970, 900)],
        "#77c36d",
    )
    draw.polygon(
        [(430, 650), (600, 900), (800, 900), (970, 650), (820, 610), (580, 610)],
        "#183250",
    )
    draw.line([(598, 716), (650, 750), (750, 750), (804, 716)], fill="#f2f7ff", width=9)

    _rounded(draw, (42, 158, 452, 224), "#182b49", radius=18)
    _center(draw, "MOST CHANNELS TODAY", 247, 181, font(25, bold=True), "#ffffff")
    colors = ["#f15f4a", "#3296d7", "#f6b64d", "#8f65d8", "#2fbf8f", "#5867d6"]
    labels = ["FAST", "AVOD", "CTV", "FAST", "VIDEO", "APP", "FAST", "CHANNEL", "AVOD"]
    boxes = [
        (60, 245, 180, 299),
        (196, 245, 316, 299),
        (332, 245, 422, 299),
        (86, 315, 176, 369),
        (194, 315, 314, 369),
        (332, 315, 432, 369),
        (62, 385, 152, 439),
        (168, 385, 288, 439),
        (305, 385, 419, 439),
    ]
    for index, box in enumerate(boxes):
        _rounded(draw, box, colors[index % len(colors)], radius=10)
        _center(
            draw,
            labels[index],
            (box[0] + box[2]) // 2,
            box[1] + 18,
            font(17, bold=True),
            "#ffffff",
        )

    draw.ellipse((78, 485, 398, 615), fill="#ffffff", outline="#c7d2df", width=3)
    _center(draw, "COMMODITY TRAP", 238, 510, font(23, bold=True), "#743f2d")
    _center(draw, "low fill / low CPM", 238, 546, font(19, bold=True), "#42526e")
    _center(draw, "weak proof of value", 238, 576, font(19, bold=True), "#42526e")

    _rounded(draw, (512, 338, 888, 516), "#fff4c2", radius=18, outline="#9c6b2f", width=5)
    _center(draw, "THE GAP", 700, 366, font(36, bold=True), "#56330d")
    gap_items = ["x unclear audience", "x weak measurement", "x limited commerce signal"]
    for i, item in enumerate(gap_items):
        draw.text((545, 420 + i * 34), item, font=font(21, bold=True), fill="#7a3b19")

    _rounded(draw, (1010, 150, 1340, 216), "#6f43b6", radius=18)
    _center(draw, "SMARTER CTV PLATFORMS", 1175, 173, font(23, bold=True), "#ffffff")
    _rounded(draw, (1074, 282, 1276, 414), "#253657", radius=22)
    _rounded(draw, (1100, 312, 1250, 384), "#eaf6ff", radius=14)
    _center(draw, "PREMIUM", 1175, 328, font(19, bold=True), "#253657")
    _center(draw, "CTV AD PRODUCT", 1175, 354, font(15, bold=True), "#253657")
    draw.polygon([(1175, 246), (1198, 292), (1152, 292)], fill="#ffd84d", outline="#b88900")

    _rounded(draw, (1018, 465, 1348, 695), "#ffffff", radius=20)
    _center(draw, "WHAT BUYERS WANT", 1183, 492, font(26, bold=True), "#17345c")
    for i, item in enumerate(
        [
            "+ verified audiences",
            "+ brand-safe context",
            "+ measurable outcomes",
            "+ premium CPM logic",
        ]
    ):
        draw.text((1062, 540 + i * 39), item, font=font(22, bold=True), fill="#20324a")

    _rounded(draw, (410, 808, 990, 868), "#17345c", radius=18)
    _center(
        draw,
        "Better Signals + Better Packaging = Better Monetization",
        700,
        829,
        font(21, bold=True),
        "#ffd84d",
    )
    _center(draw, title[:96], 700, 878, font(16, bold=True), "#31425f")
    image.save(path)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Bold.ttf" if bold else "",
        "/Library/Fonts/Arial.ttf",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _rounded(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: str,
    radius: int,
    outline: str | None = None,
    width: int = 1,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _center(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    font: ImageFont.ImageFont,
    fill: str,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    draw.text((x - (bbox[2] - bbox[0]) / 2, y), text, font=font, fill=fill)
