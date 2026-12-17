#!/usr/bin/env python3
"""Write Settings' generated glyphs, Theatre Glass row chrome, and inline
switches into images/settings/ (spec section 5.8.1).

  general.png         gearshape: a toothed wheel with a round hole
  appearance.png      sparkles: three four-pointed stars
  playback.png        play.rectangle: a rounded frame around a play triangle
  subtitles.png       captions.bubble: a speech bubble with two lines of text
  server.png          server.rack: two stacked rounded units, each with a light
  support.png         waveform.path.ecg.rectangle: a rounded frame around a
                      heartbeat trace (Support & About)
  sign_out.png        rectangle.portrait.and.arrow.right: an open frame with an
                      arrow leaving it to the right
  switch_on.png       inline boolean switch (on, #30D158 track, white right thumb),
                      logical 68x38 rasterized at 2x
  switch_off_dark.png inline boolean switch (off on dark row, #39393D track,
                      white left thumb), logical 68x38 rasterized at 2x
  switch_off_light.png
                      inline boolean switch (off on white focused row, #52525B
                      dark neutral track, white left thumb), logical 68x38 at 2x
  glass_row_{fhd,hd}.9.png
                      Theatre Glass resting row card: radius 14, white 4.5% fill,
                      1 px border (white 11% top specular to white 7% sides/bottom)
  ambient_wash.png    top radial wash, white alpha ramp tinted with the active
                      profile's colour at low opacity over #060608

Each glyph has a logical 40 px square canvas, rasterized at 2x by player-art
for aligned bilinear minification, white on transparent for blendColor:
the rail draws it at 30 px beside each category, and the pane header at 40 px
inside its 72 px icon tile. The glyphs are plain geometry drawn after the
shapes of the tvOS rail's SF Symbols on scripts/player-art.py's 48-unit grid;
no icon file is copied. Uses only the standard library, so the pixels are the
same on every machine. Run from anywhere: python3 scripts/settings-art.py
"""
import importlib.util
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("player_art", HERE / "player-art.py")
player = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(player)

SIZE = 40  # FHD px
STROKE = 1.7  # half the outline width, design units
SWITCH_SIZE = (68, 38)  # logical FHD px; rasterized at 2x
SWITCH_SCALE = 2
SWITCH_ON = (0x30, 0xD1, 0x58)
SWITCH_OFF_DARK = (0x39, 0x39, 0x3D)
SWITCH_OFF_LIGHT = (0x52, 0x52, 0x5B)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
STRETCH = 2
GLASS_RADIUS = 14


def over(top, bottom):
    """Straight-alpha (rgb, a) of top composited over bottom."""
    (rt, at), (rb, ab) = top, bottom
    a = at + ab * (1.0 - at)
    if a <= 0.0:
        return (0.0, 0.0, 0.0), 0.0
    return tuple((ct * at + cb * ab * (1.0 - at)) / a for ct, cb in zip(rt, rb)), a


def frame(left, top, right, bottom, radius):
    """A rounded rectangle's outline, STROKE * 2 units wide, centred on its edge."""
    def covered(x, y):
        outer = player.in_rounded_rect(x, y, left - STROKE, top - STROKE, right + STROKE, bottom + STROKE, radius + STROKE)
        inner = player.in_rounded_rect(x, y, left + STROKE, top + STROKE, right - STROKE, bottom - STROKE, max(radius - STROKE, 0))
        return outer and not inner
    return covered


def line(*points):
    return lambda x, y: player.near_polyline(x, y, list(points), STROKE)


def general():
    """Eight flat-topped teeth on a wheel, with a round hole in the middle."""
    def covered(x, y):
        dx, dy = x - 24, y - 24
        r = math.hypot(dx, dy)
        if r < 6.5:
            return False
        if r <= 15.5:
            return True
        # Each tooth is a band 7.5 units wide centred on its spoke.
        angle = math.atan2(dy, dx)
        spoke = round(angle / (math.pi / 4)) * (math.pi / 4)
        across = abs(r * math.sin(angle - spoke))
        return r <= 21 and across <= 3.75
    return player.glyph(SIZE, covered)


def appearance():
    """Three four-pointed concave stars (SF Symbols sparkles) on the 48-unit grid."""
    stars = ((19.2, 27.8, 17.5), (36.0, 11.0, 9.2), (38.0, 33.4, 6.2))

    def covered(x, y):
        return any(math.sqrt(abs(x - sx)) + math.sqrt(abs(y - sy)) <= math.sqrt(r) for sx, sy, r in stars)
    return player.glyph(SIZE, covered)


def playback():
    triangle = [(20, 17), (20, 31), (31.5, 24)]
    return player.glyph(SIZE, frame(5, 9, 43, 39, 6), lambda x, y: player.in_polygon(x, y, triangle))


def subtitles():
    def tail(x, y):
        return player.in_polygon(x, y, [(12, 33), (12, 43), (23, 33)])
    return player.glyph(
        SIZE,
        frame(5, 7, 43, 35, 7),
        tail,
        line((13, 18), (23, 18)), line((28, 18), (35, 18)),
        line((13, 25), (19, 25)), line((24, 25), (35, 25)),
    )


def server():
    def light(cy):
        return lambda x, y: math.hypot(x - 35, y - cy) <= 2.4
    return player.glyph(
        SIZE,
        frame(6, 7, 42, 21, 4), frame(6, 27, 42, 41, 4),
        light(14), light(34),
        line((12, 14), (22, 14)), line((12, 34), (22, 34)),
    )


def sign_out():
    return player.glyph(
        SIZE,
        line((26, 15), (26, 7), (7, 7), (7, 41), (26, 41), (26, 33)),
        line((17, 24), (42, 24)),
        line((34, 16), (42, 24), (34, 32)),
    )


def support():
    return player.glyph(
        SIZE,
        frame(5, 9, 43, 39, 6),
        line((10, 25), (17, 25), (20.5, 17), (25.5, 32), (29.5, 21), (32, 25), (38, 25)),
    )


def switch_pill(track_rgb, on, rim_rgba):
    """Crisp inline TV switch: pill track with hairline rim, white circular thumb,
    and soft drop shadow, analytically antialiased at SWITCH_SCALE (2x)."""
    w, h = SWITCH_SIZE
    scale = SWITCH_SCALE
    radius = h / 2.0
    thumb_r = (h - 8.0) / 2.0  # 15 px radius (30 px diameter, 4 px inset)
    thumb_cx = w - radius if on else radius
    thumb_cy = h / 2.0
    rim_rgb, rim_alpha = rim_rgba
    rows = []
    for py in range(h * scale):
        row = []
        y = (py + 0.5) / scale
        for px in range(w * scale):
            x = (px + 0.5) / scale
            d_track = player.art.rounded_rect_distance(x, y, w, h, radius)
            track_a = player.art.clamp(0.5 - scale * d_track)
            inner_a = player.art.clamp(0.5 - scale * player.art.rounded_rect_distance(x - 1.0, y - 1.0, w - 2.0, h - 2.0, radius - 1.0))
            rim_a = max(track_a - inner_a, 0.0) * rim_alpha
            rgb, a = over((rim_rgb, rim_a), (track_rgb, track_a))
            # Soft thumb shadow clipped inside track.
            d_shadow = math.hypot(x - thumb_cx, y - (thumb_cy + 1.2)) - (thumb_r + 1.0)
            shadow_a = player.art.clamp((1.8 - d_shadow) / 3.2) * 0.28 * track_a
            rgb, a = over((BLACK, shadow_a), (rgb, a))
            # Crisp white thumb.
            d_thumb = math.hypot(x - thumb_cx, y - thumb_cy) - thumb_r
            thumb_a = player.art.clamp(0.5 - scale * d_thumb)
            rgb, a = over((WHITE, thumb_a), (rgb, a))
            row.append(tuple(round(c) for c in rgb) + (round(255 * a),))
        rows.append(row)
    return rows


def nine_patch_rgba(pixels):
    """Add 1 px Android/Roku 9-patch border stretching the middle STRETCH px."""
    height, width = len(pixels), len(pixels[0])
    clear, mark = (0, 0, 0, 0), (0, 0, 0, 255)
    first_x = (width - STRETCH) // 2 + 1
    first_y = (height - STRETCH) // 2 + 1
    rows = [[mark if first_x <= x < first_x + STRETCH else clear for x in range(width + 2)]]
    for y, line_px in enumerate(pixels, start=1):
        rows.append([mark if first_y <= y < first_y + STRETCH else clear] + list(line_px) + [mark])
    rows.append([clear] + [mark] * width + [clear])
    return rows


def glass_row(radius):
    """Theatre Glass resting row 9-patch: white 4.5% fill, 1 px white 7% border
    with white 11% specular hairline along the top edge."""
    size = 2 * radius + STRETCH
    fill = player.art.shape_alpha(size, size, radius)
    inner = player.art.shape_alpha(size, size, radius - 1, inset=1)
    pixels = []
    for y in range(size):
        # Top half uses specular hairline (11%), fading smoothly to 7% border.
        t = player.art.clamp(y / max(radius, 1))
        border_alpha = 0.11 + (0.07 - 0.11) * t
        row = []
        for x in range(size):
            ring = max(fill[y][x] - inner[y][x], 0.0)
            rgb, a = over((WHITE, border_alpha * ring), (WHITE, 0.045 * fill[y][x]))
            row.append(tuple(round(c) for c in rgb) + (round(255 * a),))
        pixels.append(row)
    return nine_patch_rgba(pixels)


def ambient_wash(width=128, height=64):
    """Top-centred elliptical ambient wash in white, tinted by profile colour."""
    rows = []
    cx = width / 2.0
    for y in range(height):
        row = []
        ny = (y + 0.5) / height
        for x in range(width):
            nx = (x + 0.5 - cx) / (width * 0.55)
            d = math.hypot(nx, ny)
            a = max(0.0, 1.0 - d) ** 1.7
            row.append(WHITE + (round(255 * a),))
        rows.append(row)
    return rows


def images():
    yield "general.png", general()
    yield "appearance.png", appearance()
    yield "playback.png", playback()
    yield "subtitles.png", subtitles()
    yield "server.png", server()
    yield "support.png", support()
    yield "sign_out.png", sign_out()
    yield "switch_on.png", switch_pill(SWITCH_ON, True, (BLACK, 0.12))
    yield "switch_off_dark.png", switch_pill(SWITCH_OFF_DARK, False, (WHITE, 0.10))
    yield "switch_off_light.png", switch_pill(SWITCH_OFF_LIGHT, False, (BLACK, 0.14))
    yield "glass_row_fhd.9.png", glass_row(GLASS_RADIUS)
    yield "glass_row_hd.9.png", glass_row(player.art.hd(GLASS_RADIUS))
    yield "ambient_wash.png", ambient_wash()


def main():
    out = HERE.parent / "images" / "settings"
    out.mkdir(parents=True, exist_ok=True)
    written = set()
    for name, rows in images():
        (out / name).write_bytes(player.art.png(rows))
        written.add(name)
        print(f"images/settings/{name}  {len(rows[0])}x{len(rows)}")
    for stale in sorted(out.glob("*.png")):
        if stale.name not in written:
            stale.unlink()
            print(f"removed images/settings/{stale.name}")


if __name__ == "__main__":
    main()
