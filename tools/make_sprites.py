"""Generates the sprites used by the game and saves them in img/.

Run it from the project root:  python3 tools/make_sprites.py
Requires Pillow (pip install pillow). The game itself does not need Pillow.
"""

from pathlib import Path

from PIL import Image, ImageDraw

TILE = 24  # final sprite size in pixels
SCALE = 4  # drawn 4x bigger and shrunk, for smooth edges
S = TILE * SCALE

BACKGROUND = "#05060F"
WALL_FILL = "#0B1440"
WALL_BORDER = "#2D5BFF"
DOT = "#FFD8A8"
DOOR = "#F48FB1"
MUD = "#5A3A1E"
MUD_SPOTS = "#7A5230"
PLAYER = "#FFD23F"
EYE_WHITE = "#FFFFFF"
EYE_PUPIL = "#1A237E"
HOUND = "#B266FF"
TRACKER = "#3DDC84"
STRATEGIST = "#C9D1E0"
TRAPPER = "#FF4D6D"
FRIGHTENED_BODY = "#2121DE"
FRIGHTENED_FACE = "#FFD8A8"
FLASH_BODY = "#FFFFFF"
FLASH_FACE = "#E5383B"

IMG_DIR = Path(__file__).resolve().parent.parent / "img"

# Bit used for each neighbour that is also a wall.
UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8


def new_tile(color=BACKGROUND):
    image = Image.new("RGB", (S, S), color)
    return image, ImageDraw.Draw(image)


def save(image, name):
    image.resize((TILE, TILE), Image.Resampling.LANCZOS).save(IMG_DIR / f"{name}.png")


def make_wall(mask):
    """A wall tile. The border is drawn only on the sides that face a
    non-wall tile, so neighbouring walls merge into one continuous wall."""
    image, draw = new_tile(WALL_FILL)
    width = 3 * SCALE

    if not mask & UP:
        draw.rectangle([0, 0, S, width], fill=WALL_BORDER)
    if not mask & RIGHT:
        draw.rectangle([S - width, 0, S, S], fill=WALL_BORDER)
    if not mask & DOWN:
        draw.rectangle([0, S - width, S, S], fill=WALL_BORDER)
    if not mask & LEFT:
        draw.rectangle([0, 0, width, S], fill=WALL_BORDER)

    save(image, f"wall_{mask}")


def make_dot():
    image, draw = new_tile()
    r = 2.5 * SCALE
    draw.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=DOT)
    save(image, "dot")


def make_power():
    image, draw = new_tile()
    r = 7 * SCALE
    draw.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=DOT)
    save(image, "power")


def make_door():
    image, draw = new_tile()
    draw.rectangle([0, S / 2 - 2 * SCALE, S, S / 2 + 2 * SCALE], fill=DOOR)
    save(image, "door")


def make_mud():
    image, draw = new_tile(MUD)
    r = 2 * SCALE
    for x, y in ((6, 6), (16, 9), (9, 17), (19, 19)):
        draw.ellipse(
            [x * SCALE - r, y * SCALE - r, x * SCALE + r, y * SCALE + r], fill=MUD_SPOTS
        )
    save(image, "mud")


def make_player(direction, mouth_angle):
    """The player: a yellow circle with its mouth facing `direction`."""
    image, draw = new_tile()
    margin = 2 * SCALE
    draw.pieslice(
        [margin, margin, S - margin, S - margin],
        start=mouth_angle + 35,
        end=mouth_angle - 35 + 360,
        fill=PLAYER,
    )
    save(image, f"player_{direction}")


def draw_ghost_body(draw, color):
    """The ghost silhouette: a round head, a body and a wavy bottom."""
    m = 2 * SCALE  # margin around the body
    top, bottom = m, S - m
    left, right = m, S - m
    radius = (right - left) / 2

    # Head (half circle) and body.
    draw.pieslice([left, top, right, top + 2 * radius], start=180, end=360, fill=color)
    draw.rectangle([left, top + radius, right, bottom - 3 * SCALE], fill=color)

    # Wavy bottom made of three triangles.
    width = (right - left) / 3
    for i in range(3):
        x = left + i * width
        draw.polygon(
            [
                (x, bottom - 3 * SCALE),
                (x + width, bottom - 3 * SCALE),
                (x + width / 2, bottom),
            ],
            fill=color,
        )


def draw_eyes(draw, d_x, d_y):
    """White eyes with the pupils moved towards the direction (d_x, d_y)."""
    for eye_x in (S * 0.36, S * 0.64):
        eye_y = S * 0.42
        r = 3.5 * SCALE
        draw.ellipse([eye_x - r, eye_y - r, eye_x + r, eye_y + r], fill=EYE_WHITE)
        p = 1.8 * SCALE
        px, py = eye_x + d_x * 1.5 * SCALE, eye_y + d_y * 1.5 * SCALE
        draw.ellipse([px - p, py - p, px + p, py + p], fill=EYE_PUPIL)


def make_ghost(name, color, direction, d_x, d_y):
    """A ghost whose eyes look towards `direction`."""
    image, draw = new_tile()
    draw_ghost_body(draw, color)
    draw_eyes(draw, d_x, d_y)
    save(image, f"{name}_{direction}")


def make_eyes(direction, d_x, d_y):
    """Only the eyes: an eaten ghost going back home."""
    image, draw = new_tile()
    draw_eyes(draw, d_x, d_y)
    save(image, f"eyes_{direction}")


def make_frightened(name, body, face):
    """A frightened ghost: plain body, small eyes and a zigzag mouth."""
    image, draw = new_tile()
    draw_ghost_body(draw, body)
    r = 1.8 * SCALE
    for eye_x in (S * 0.38, S * 0.62):
        draw.ellipse([eye_x - r, S * 0.40 - r, eye_x + r, S * 0.40 + r], fill=face)
    mouth = [
        (S * (0.25 + 0.1 * i), S * (0.66 if i % 2 == 0 else 0.60)) for i in range(6)
    ]
    draw.line(mouth, fill=face, width=int(1.5 * SCALE))
    save(image, name)


if __name__ == "__main__":
    IMG_DIR.mkdir(exist_ok=True)
    for mask in range(16):
        make_wall(mask)
    make_dot()
    make_power()
    make_door()
    make_mud()
    # Angles start at 3 o'clock and grow clockwise.
    for direction, angle in (("right", 0), ("down", 90), ("left", 180), ("up", 270)):
        make_player(direction, angle)
    for direction, d_x, d_y in (
        ("up", 0, -1),
        ("down", 0, 1),
        ("left", -1, 0),
        ("right", 1, 0),
    ):
        make_ghost("hound", HOUND, direction, d_x, d_y)
        make_ghost("tracker", TRACKER, direction, d_x, d_y)
        make_ghost("strategist", STRATEGIST, direction, d_x, d_y)
        make_ghost("trapper", TRAPPER, direction, d_x, d_y)
        make_eyes(direction, d_x, d_y)
    make_frightened("frightened", FRIGHTENED_BODY, FRIGHTENED_FACE)
    make_frightened("frightened_flash", FLASH_BODY, FLASH_FACE)
    print(f"Sprites saved in {IMG_DIR}")
