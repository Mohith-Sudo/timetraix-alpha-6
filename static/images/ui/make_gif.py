import math
from collections import deque
from PIL import Image, ImageDraw, ImageFont, ImageFilter

raw = Image.open("character.png").convert("RGBA")
w0, h0 = raw.size
px = raw.load()
bg_r, bg_g, bg_b, _ = px[0, 0]


def is_cream(x, y):
    r, g, b, a = px[x, y]
    if a == 0:
        return False
    return abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b) < 75


def flood_clear(sx, sy):
    if not (0 <= sx < w0 and 0 <= sy < h0):
        return
    if not is_cream(sx, sy):
        return
    q = deque([(sx, sy)])
    visited = set([(sx, sy)])
    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w0 and 0 <= ny < h0 and (nx, ny) not in visited:
                visited.add((nx, ny))
                if is_cream(nx, ny):
                    q.append((nx, ny))


# Exterior cream only — keeps face, hands, eyebrows intact
for seed in ((0, 0), (w0 - 1, 0), (0, h0 - 1), (w0 - 1, h0 - 1)):
    flood_clear(*seed)

# Clear pale cream pockets inside left/right arm loops (#fdf6ec), not warmer peach skin
for y in range(h0):
    for x in range(w0):
        r, g, b, a = px[x, y]
        if a == 0:
            continue
        if r > 230 and g > 220 and b > 205 and (r - b) < 35:
            px[x, y] = (0, 0, 0, 0)

# Color decontamination: strip outer white/cream anti-aliased halo on border pixels
alpha_map = [[px[x, y][3] for x in range(w0)] for y in range(h0)]
DIRS8 = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
BG_CREAM = (253, 246, 236)


def touches_transparent(x, y):
    for dx, dy in DIRS8:
        nx, ny = x + dx, y + dy
        if not (0 <= nx < w0 and 0 <= ny < h0) or alpha_map[ny][nx] == 0:
            return True
    return False


for y in range(h0):
    for x in range(w0):
        r, g, b, a = px[x, y]
        if a == 0:
            continue
        is_border = touches_transparent(x, y)
        is_semi = 0 < a < 255
        if not (is_border or is_semi):
            continue
        # Pale cream fringe → fully transparent
        if is_border and r > 190 and g > 180 and b > 165:
            px[x, y] = (0, 0, 0, 0)
            continue
        # Un-matte RGB from original cream backdrop and tighten alpha
        af = a / 255.0
        nr = max(0, min(255, int(round((r - (1.0 - af) * BG_CREAM[0]) / af))))
        ng = max(0, min(255, int(round((g - (1.0 - af) * BG_CREAM[1]) / af))))
        nb = max(0, min(255, int(round((b - (1.0 - af) * BG_CREAM[2]) / af))))
        na = max(0, int((a - 90) * (255 / 165)))
        px[x, y] = (0, 0, 0, 0) if na == 0 else (nr, ng, nb, na)

r_ch, g_ch, b_ch, a_ch = raw.split()
# Subtle edge feather on alpha only — no MinFilter (protects fingers/eyebrows)
a_ch = a_ch.filter(ImageFilter.GaussianBlur(0.4))
clean_char = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch)).resize((400, 400), Image.Resampling.LANCZOS)

# Snap character flush to bottom edge (y = 400)
bbox = clean_char.getbbox()
if bbox:
    left, top, right, bottom = bbox
    cropped = clean_char.crop(bbox)
    bottom_gap = 400 - bottom
    snapped_char = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    snapped_char.paste(cropped, (left, top + bottom_gap), cropped)
else:
    snapped_char = clean_char
    bottom_gap = 0

width, height = 400, 400
center_x = 195
center_y = 75 + bottom_gap
radius_x, radius_y = 95, 22
colors = ["#38bdf8", "#fb7185", "#2dd4bf", "#facc15"]
total_frames = 48
frames = []

for f in range(total_frames):
    frame = Image.new("RGBA", (width, height), (11, 25, 56, 255))  # #0b1938
    q_items = []
    for i, color in enumerate(colors):
        angle = (2 * math.pi * f / total_frames) + (i * math.pi / 2)
        x = center_x + radius_x * math.cos(angle)
        y = center_y + radius_y * math.sin(angle)
        depth = math.sin(angle)
        scale = 0.75 + 0.35 * ((depth + 1) / 2)
        q_items.append((depth, x, y, scale, color))

    for depth, x, y, scale, color in q_items:
        if depth < 0:
            draw = ImageDraw.Draw(frame)
            font = ImageFont.load_default(size=int(42 * scale))
            draw.text((x, y), "?", fill=color, font=font, anchor="mm")

    frame = Image.alpha_composite(frame, snapped_char)

    for depth, x, y, scale, color in q_items:
        if depth >= 0:
            draw = ImageDraw.Draw(frame)
            font = ImageFont.load_default(size=int(42 * scale))
            draw.text((x, y), "?", fill=color, font=font, anchor="mm")

    frames.append(frame.convert("P", palette=Image.ADAPTIVE))

frames[0].save(
    "forgot-password.gif",
    save_all=True,
    append_images=frames[1:],
    duration=45,
    loop=0,
)
print(f"Snapped down by {bottom_gap}px! Saved forgot-password.gif!")
