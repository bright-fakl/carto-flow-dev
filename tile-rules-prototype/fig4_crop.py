"""Asia and New York: flat cost, plain distance cost (fig4), distance cost with a minimum (fig4b)."""
from PIL import Image
def panel(path, row, col):
    im = Image.open(path); w, h = im.size[0] // 2, im.size[1] // 4
    return im.crop((col * w, row * h, (col + 1) * w, (row + 1) * h))
rows = [[panel(a, r, c) for a, c in ((a1, 0), (a1, 1), (b1, 1))] for a1, b1, r in (("fig4_1.png", "fig4b_1.png", 0), ("fig4_2.png", "fig4b_2.png", 0))]
w, h = rows[0][0].size
out = Image.new("RGB", (3 * w, 2 * (h - 40)), "white")
for j, ps in enumerate(rows):
    for i, p in enumerate(ps):
        out.paste(p.crop((0, 0, w, h - 40)), (i * w, j * (h - 40)))
out.save("fig4_asia_ny.png")
