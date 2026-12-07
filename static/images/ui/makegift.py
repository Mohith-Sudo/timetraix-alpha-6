import math
from PIL import Image, ImageDraw, ImageFont

# 1. Load your clean character image from the same folder
base = Image.open("character.png").convert("RGBA").resize((400, 400))
width, height = base.size

# 2. 3D circular halo orbit settings right on top of his head
center_x, center_y = 195, 68   # Crown of his head
radius_x, radius_y = 95, 22    # Tilted circular path
colors = ["#3b66f5", "#e63946", "#1d9a8b", "#f5b027"]
total_frames = 48

frames = []

for f in range(total_frames):
    # Soft cream circle background
    frame = Image.new("RGBA", (width, height), (253, 246, 236, 255))
    
    q_items = []
    for i, color in enumerate(colors):
        angle = (2 * math.pi * f / total_frames) + (i * math.pi / 2)
        x = center_x + radius_x * math.cos(angle)
        y = center_y + radius_y * math.sin(angle)
        depth = math.sin(angle)  # +1 = front of head, -1 = behind head
        scale = 0.75 + 0.35 * ((depth + 1) / 2)
        q_items.append((depth, x, y, scale, color))

    # Draw question marks BEHIND his head first
    for depth, x, y, scale, color in q_items:
        if depth < 0:
            draw = ImageDraw.Draw(frame)
            font_size = int(42 * scale)
            font = ImageFont.load_default(size=font_size)
            draw.text((x, y), "?", fill=color, font=font, anchor="mm")

    # Layer the character in the middle
    frame = Image.alpha_composite(frame, base)

    # Draw question marks IN FRONT of his head
    for depth, x, y, scale, color in q_items:
        if depth >= 0:
            draw = ImageDraw.Draw(frame)
            font_size = int(42 * scale)
            font = ImageFont.load_default(size=font_size)
            draw.text((x, y), "?", fill=color, font=font, anchor="mm")

    frames.append(frame.convert("P", palette=Image.ADAPTIVE))

# 3. Export looping GIF into the same ui folder
frames[0].save(
    "forgot-password.gif",
    save_all=True,
    append_images=frames[1:],
    duration=45,
    loop=0
)
print("Saved forgot-password.gif successfully!")
