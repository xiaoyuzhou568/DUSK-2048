"""After Sunset palette and the scalable Tk title illustration."""
BG = "#09182b"
SURFACE = "#10243c"
PANEL = "#152b43"
CELL = "#20364b"
EDGE = "#375069"
INK = "#f4ebdd"
MUTED = "#a8bac9"
GOLD = "#f2bd70"
LIGHT = "#ffd99a"
DARK = "#312732"
UI = "Microsoft YaHei UI"

# Background and numeral colors are paired explicitly for contrast.
TILES = {
    2: ("#f2e7d5", DARK), 4: ("#ebc59f", DARK),
    8: ("#efa16e", DARK), 16: ("#ea8a62", DARK),
    32: ("#dc7969", DARK), 64: ("#a94747", "#fff5e8"),
    128: ("#bb813d", "#211b20"), 256: ("#e2ab52", DARK),
    512: ("#edbf62", DARK), 1024: ("#f6cc78", DARK),
    2048: ("#ffdf94", DARK),
}


def mix(first, second, amount):
    channels = [round(int(first[i:i+2], 16) * (1-amount) + int(second[i:i+2], 16) * amount)
                for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(channels)


def draw_sky(canvas, w, h):
    canvas.delete("all")
    sky = "#16283d"
    canvas.create_rectangle(0, 0, w, h, fill=sky, outline="")
    sx, sy = w * .79, h * .53
    for step in range(90):
        t = step / 89
        rx, ry = (1 - .80*t)*w*.34, (1 - .78*t)*h*.94
        canvas.create_oval(sx-rx, sy-ry, sx+rx, sy+ry,
                           fill=mix(sky, "#88635d", t*t), outline="")
    radius = h * .20
    canvas.create_oval(sx-radius, sy-radius, sx+radius, sy+radius, fill="#ffd194", outline="")
    for ridge, color in [
        ([(0,.87),(.23,.82),(.45,.76),(.63,.53),(.70,.62),(.82,.51),(1,.74)], "#5a4d59"),
        ([(0,.88),(.30,.86),(.51,.79),(.66,.70),(.79,.76),(.93,.61),(1,.66)], "#374052"),
        ([(0,.95),(.27,.91),(.46,.94),(.63,.79),(.75,.83),(.89,.76),(1,.81)], "#203448"),
    ]:
        points = [(px*w, py*h) for px, py in ridge] + [(w,h),(0,h)]
        canvas.create_polygon(points, fill=color, outline="")
    title = canvas.create_text(17, h*.36, text="DUSK", anchor="w", fill=INK, font=("Georgia", -43))
    canvas.create_text(canvas.bbox(title)[2]+8, h*.36, text="2048", anchor="w",
                       fill=LIGHT, font=("Georgia", -40, "italic"))
    canvas.create_text(20, h*.79, text="AFTER SUNSET   /   暮色之后", anchor="w",
                       fill="#e5cbb4", font=(UI, -12))
