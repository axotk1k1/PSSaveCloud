"""Make the app icon: PSSaveCloud.jpg -> 512x512 RGBA PNG with a smooth squircle mask.

The dark field around the artwork's rounded square is found and cropped off first.

Needs Pillow. Writes ps5/assets/PSSaveCloud.png (built into the dashboard) and
PSSaveCloud.png (used by README.md), and the 128 px ps5/assets/PSSaveCloud-128.png (shown in
the dashboard's sidebar).
"""
from pathlib import Path
from statistics import median

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SIZE = 512
SCALE = 4        # the mask is drawn this much larger, then shrunk, for smooth edges
EXPONENT = 5.4   # superellipse |x|^n + |y|^n <= 1, fitted just inside the artwork's corners
STEP = 4         # an edge is a colour change across this many pixels ...
THRESHOLD = 24   # ... of at least this much (sum of the R, G and B differences)


def squircle_mask(size, scale=SCALE, exponent=EXPONENT):
    big = size * scale
    half = big / 2
    powers = [abs((i + 0.5 - half) / half) ** exponent for i in range(big)]
    rows = bytearray()
    for y in powers:
        rows += bytes(255 if x + y <= 1 else 0 for x in powers)
    return Image.frombytes('L', (big, big), bytes(rows)).resize((size, size), Image.Resampling.LANCZOS)


def first_edge(pixels, line):
    """Distance along the line to the first sharp colour change, or None."""
    for i in range(STEP, len(line)):
        if sum(abs(a - b) for a, b in zip(pixels[line[i]], pixels[line[i - STEP]])) > THRESHOLD:
            return i
    return None


def artwork_box(image):
    """Bounds (left, top, right, bottom) of the rounded square inside the dark field.

    Each side is scanned inwards along lines through the middle of the image, where the
    sides are straight; the median ignores a line that hits something else.
    """
    width, height = image.size
    pixels = image.load()
    rows = [height * n // 20 for n in range(6, 15)]
    columns = [width * n // 20 for n in range(6, 15)]
    sides = {
        'left': [[(x, y) for x in range(width // 4)] for y in rows],
        'top': [[(x, y) for y in range(height // 4)] for x in columns],
        'right': [[(width - 1 - x, y) for x in range(width // 4)] for y in rows],
        'bottom': [[(x, height - 1 - y) for y in range(height // 4)] for x in columns],
    }
    inset = {}
    for side, lines in sides.items():
        found = [d for d in (first_edge(pixels, line) for line in lines) if d is not None]
        if len(found) <= len(lines) // 2:
            raise SystemExit(f'The {side} edge of the rounded square was not found')
        inset[side] = round(median(found))
    return inset['left'], inset['top'], width - inset['right'], height - inset['bottom']


def main():
    with Image.open(ROOT / 'PSSaveCloud.jpg') as source:
        image = source.convert('RGB')
    box = artwork_box(image)
    width, height = box[2] - box[0], box[3] - box[1]
    if abs(width - height) > 0.05 * max(width, height):
        raise SystemExit(f'The area found is not square: {width}x{height}')
    print(f'artwork: {box}, {width}x{height}')
    # The few percent between the artwork's width and height are evened out here.
    icon = image.crop(box).resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    icon.putalpha(squircle_mask(SIZE))
    small = icon.resize((128, 128), Image.Resampling.LANCZOS)  # the dashboard's sidebar
    for target, picture in ((ROOT / 'ps5/assets/PSSaveCloud.png', icon), (ROOT / 'PSSaveCloud.png', icon),
                            (ROOT / 'ps5/assets/PSSaveCloud-128.png', small)):
        target.parent.mkdir(parents=True, exist_ok=True)
        picture.save(target, optimize=True)
        print(f'{target.relative_to(ROOT)}: {target.stat().st_size} bytes')


if __name__ == '__main__':
    main()
