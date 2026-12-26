"""Рисует блюда для готовых рецептов, чтобы карточки в макете не были пустыми.

Картинки абстрактные и лежат в uploads/seed. Свои фото загружай через POST /upload.
"""

import random
from math import cos, pi, sin

from .config import UPLOAD_DIR

# фон, еда, акцент, зелень
PALETTES = {
    "Завтраки": ("#C9D8A2", "#F5C634", "#FFFFFF", "#F4B79F"),
    "Супы": ("#F4B79F", "#D9683C", "#FFE9C7", "#7F9A3E"),
    "Горячее": ("#C9D8A2", "#D99A3D", "#8A4B2A", "#5F7A2B"),
    "Десерты": ("#E4E9D9", "#8A5A3C", "#F4B79F", "#FFFFFF"),
}


def poster_url(number: int, title: str, category: str) -> str:
    folder = UPLOAD_DIR / "seed"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"recipe-{number:02}.svg"
    if not path.exists():
        path.write_text(_draw(title, category), encoding="utf-8")
    return f"/uploads/seed/{path.name}"


def _draw(title: str, category: str) -> str:
    rnd = random.Random(title)  # у одного названия всегда одна и та же картинка
    back, food, accent, green = PALETTES[category]
    parts = [
        f'<rect width="600" height="600" fill="{back}"/>',
        '<circle cx="300" cy="300" r="262" fill="#2B3517" opacity=".12"/>',
        '<circle cx="300" cy="292" r="256" fill="#FFFFFF"/>',
        '<circle cx="300" cy="292" r="206" fill="#F1F3EA"/>',
        f'<circle cx="300" cy="292" r="182" fill="{food}"/>',
    ]
    for i in range(26):  # кусочки на тарелке
        angle, far = rnd.uniform(0, 2 * pi), rnd.uniform(0, 145)
        x, y = 300 + far * cos(angle), 292 + far * sin(angle)
        color = (accent, green, accent)[i % 3]
        if i % 2:
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.randint(10, 26)}" fill="{color}"/>')
        else:
            parts.append(
                f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rnd.randint(18, 34)}" ry="{rnd.randint(8, 13)}" '
                f'fill="{color}" transform="rotate({rnd.randint(0, 180)} {x:.0f} {y:.0f})"/>'
            )
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" width="600" height="600">{"".join(parts)}</svg>\n'
