#!/usr/bin/env python3
"""Write the player's generated art into images/player/ (spec section 5.7, tvOS's sizes).

  capsule_{66,46,62,84}_{fill,ring}_{fhd,hd}.9.png, capsule_{36,30}_fill_{fhd,hd}.9.png
                          capsules of exactly that height, filled or as a 1 px
                          outline: the transport's buttons (66), the rate chip and busy capsule (36),
                          a chapter card's time (30), tabs (46), the error buttons (62, its ring
                          the 4 px focus stroke), and the hold indicator's chip (84)
  capsule_26_ring_{fhd,hd}.9.png
                          Info's outlined badges
  capsule_44_{fill,ring}_{fhd,hd}.9.png
                          Up Next's auto-play toggle outline (2 px)
  rounded_{8,10,20,28}_fill_{fhd,hd}.9.png, rounded_28_ring_{fhd,hd}.9.png
                          rounded rectangles, the 28 also as a 1 px outline: track
                          rows (8), setting rows (10), the preview card and a
                          chapter card (20), and the menus, their pickers, and the
                          notice card (28)
  frame_14_{fhd,hd}.9.png a preview or chapter thumbnail's corners outside radius 14,
                          tinted to the card's colour
  knob.png, knob_scrub.png
                          the scrubber's 30 px knob, and the 42 px knob with
                          its 8 px white 55% stroke (4 px of it outside)
  live_shade.png          2x256 black alpha ramp behind the live player's text and buttons
  controls_gradient.png   2x256 black alpha ramp, stretched over y 480..1080:
                          clear to 94% with a cubic ease-out, covering the
                          series, title, tag, scrubber, times, and buttons
  play.png, pause.png     44 px glyphs (tvOS's 30 pt play.fill and pause.fill)
  skip_back.png, skip_forward.png, up_next.png, close.png
                          36 px glyphs (25 pt): a circular arrow each way with
                          room for the skip interval, Next Up's forward.end.fill,
                          and a cross
  audio.png, subtitles.png, playback.png
                          the menu buttons' 36 px glyphs: speaker.wave.2,
                          captions.bubble, and slider.horizontal.3
  chapters.png, info_row.png, stats.png, search.png
                          the menu rows' rectangle.stack, info.circle, chart.bar,
                          and magnifyingglass outlines, 36 px
  live_plate.png, live_hero_plate.png, live_disc.png
                          Live TV's plate behind a channel's logo on a card (402x226,
                          radius 20) and in the guide's panel (348x196, radius 22,
                          with its waves): Apple TV's ramps from the top left, 90%
                          to 32% and 72% to 12%; and the 50 px disc under Play
  channels.png, guide.png, star.png, on_now.png, collections.png
                          Live TV's 36 px station list, schedule grid, favorite,
                          On Now tiles and stacked cards (rectangle.stack.fill)
  moon.png                the sleep timer (moon.fill), 36 px
  channel_up.png, channel_down.png
                          station change controls
  seek_back.png, seek_forward.png
                          the rate chips' double triangles (backward.fill,
                          forward.fill), 40x28
  skip_end.png            Skip Recap's forward.end.fill, 30 px
  check.png, chevron.png  the Options rows' check (20 pt checkmark) and
                          chevron (15 pt chevron.right)
  warning.png, info.png   40 px exclamationmark.triangle.fill and
                          info.circle.fill: the error screen and the notices
  keep_watching.png, back.png
                          Up Next's rectangle.inset.filled and chevron.left, 30 px

Shapes and glyphs are white, so the player tints them with a Poster's blendColor
and opacity. The controls gradient is black with its opacity baked in. The
glyphs are plain geometry drawn here after the shapes of tvOS's
SF Symbols, on a 48-unit design grid scaled to each canvas; no icon file is
copied. The 9-patches follow scripts/first-run-art.py: HD sizes are the FHD
sizes times 2/3, a capsule's radius is half its height less 1 px, a 2 px band
stretches in the middle, and 1 px outlines stay 1 px in HD.

Glyph canvases are rendered at 2x the logical sizes above, directly from the
same design grid. At the FHD layout size, aligned bilinear minification
averages each 2x2 texel block and preserves the antialiased edge coverage.
Layout sizes and optical offsets stay the same; the 9-patches and scrubber
knobs keep their existing resolution.
Glyph edges are antialiased by 8x8 supersampling. Uses only the standard
library, so the pixels are the same on every machine. Run from anywhere:
python3 scripts/player-art.py
"""
import importlib.util
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("first_run_art", HERE / "first-run-art.py")
art = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(art)

GRID = 48  # glyph design units
GLYPH_SCALE = 2  # intrinsic pixels per logical FHD pixel
SAMPLES = 8
WHITE = (255, 255, 255)
STRETCH = 2


def coverage(covered, width, height):
    """Per-pixel alpha (0-1) over width x height for a predicate in design units."""
    scale = GRID / max(width, height)
    left = (GRID - width * scale) / 2
    top = (GRID - height * scale) / 2
    rows = []
    for py in range(height):
        row = []
        for px in range(width):
            hits = sum(
                covered(left + (px + (sx + 0.5) / SAMPLES) * scale, top + (py + (sy + 0.5) / SAMPLES) * scale)
                for sy in range(SAMPLES) for sx in range(SAMPLES))
            row.append(hits / SAMPLES ** 2)
        rows.append(row)
    return rows


def in_polygon(x, y, points):
    inside = False
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def near_segment(x, y, a, b, half_width):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy) <= half_width


def near_polyline(x, y, points, half_width):
    return any(near_segment(x, y, a, b, half_width) for a, b in zip(points, points[1:]))


def in_rect(x, y, left, top, right, bottom):
    return left <= x <= right and top <= y <= bottom


def in_rounded_rect(x, y, left, top, right, bottom, radius):
    if not in_rect(x, y, left, top, right, bottom):
        return False
    cx = min(max(x, left + radius), right - radius)
    cy = min(max(y, top + radius), bottom - radius)
    return math.hypot(x - cx, y - cy) <= radius


def glyph(size, *shapes, height=None, cut=(), scale=GLYPH_SCALE):
    """Render a logical size (x height) canvas at scale, preserving its design grid."""
    def covered(x, y):
        return any(shape(x, y) for shape in shapes) and not any(hole(x, y) for hole in cut)
    return art.rgba(coverage(covered, size * scale, (height or size) * scale), WHITE)


# --- Glyphs ---------------------------------------------------------------------------


def play():
    return glyph(44, lambda x, y: in_polygon(x, y, [(15, 9), (15, 39), (39, 24)]))


def pause():
    return glyph(44, lambda x, y: in_rounded_rect(x, y, 12, 9, 20, 39, 2), lambda x, y: in_rounded_rect(x, y, 28, 9, 36, 39, 2))


def skip_arrow(mirror):
    """A ring open at the top left with an arrowhead pointing back along it; mirrored, forward."""
    cx, cy, radius, half = 24, 26, 17, 2.0
    gap_from, gap_to = 225, 270  # degrees, y down, clockwise from the +x axis

    def ring(x, y):
        if mirror:
            x = GRID - x
        if abs(math.hypot(x - cx, y - cy) - radius) > half:
            return False
        angle = math.degrees(math.atan2(y - cy, x - cx)) % 360
        return not gap_from < angle < gap_to

    def head(x, y):
        if mirror:
            x = GRID - x
        top = cy - radius
        return in_polygon(x, y, [(cx + 1, top - 7), (cx + 1, top + 7), (cx - 8, top)])

    return glyph(36, ring, head)


def stack():
    """rectangle.stack.fill: a filled card with two narrower edges behind it."""
    return glyph(36, lambda x, y: in_rounded_rect(x, y, 6, 19, 42, 42, 4),
                 lambda x, y: in_rounded_rect(x, y, 10, 12.5, 38, 16, 1.6),
                 lambda x, y: in_rounded_rect(x, y, 14, 6, 34, 9.5, 1.6))


def channel_list():
    shapes = []
    for y in (10, 24, 38):
        shapes.append(lambda x, py, y=y: math.hypot(x - 7, py - y) <= 3.5)
        shapes.append(lambda x, py, y=y: near_segment(x, py, (17, y), (42, y), 2.5))
    return glyph(36, *shapes)


def on_now():
    return glyph(36, *(lambda x, y, l=l, t=t: in_rounded_rect(x, y, l, t, l + 17, t + 17, 4)
                       for l in (4, 27) for t in (4, 27)))


def schedule():
    return glyph(36, lambda x, y: in_rounded_rect(x, y, 3, 5, 45, 43, 5),
                 cut=tuple(lambda x, y, l=l, r=r, top=top:
                           in_rounded_rect(x, y, l, top, r, top + 10, 1)
                           for l, r in ((7, 17), (21, 41)) for top in (15, 29)))


def channel_arrow(up):
    edge, middle = (31, 15) if up else (17, 33)
    return glyph(36, lambda x, y: near_polyline(x, y, [(7, edge), (24, middle), (41, edge)], 3.2))


def favorite():
    points = [(24 + radius * math.sin(i * math.pi / 5), 25 - radius * math.cos(i * math.pi / 5))
              for i, radius in enumerate((23, 11) * 5)]
    return glyph(36, lambda x, y: in_polygon(x, y, points))


def favorite_outline():
    def star(outer, inner):
        return [(24 + radius * math.sin(i * math.pi / 5), 25 - radius * math.cos(i * math.pi / 5))
                for i, radius in enumerate((outer, inner) * 5)]
    whole, inside = star(23, 11), star(15.5, 7)
    return glyph(36, lambda x, y: in_polygon(x, y, whole), cut=(lambda x, y: in_polygon(x, y, inside),))


def filter_lines():
    """line.3.horizontal.decrease: three lines, each shorter than the one above."""
    return glyph(36, *(lambda x, y, row=row, half=half: near_segment(x, y, (24 - half, row), (24 + half, row), 2)
                       for row, half in ((13, 19), (24, 13), (35, 7))))


def radio_waves():
    """dot.radiowaves.left.and.right: a dot with two waves on each side."""
    def waves(x, y):
        dx, dy = abs(x - 24), y - 24
        return any(abs(math.hypot(dx, dy) - radius) <= 1.7 and abs(math.atan2(dy, dx)) < .82 for radius in (11, 19))
    return glyph(36, waves, lambda x, y: math.hypot(x - 24, y - 24) <= 4)


def moon():
    """moon.fill: a disc with a disc cut out of its corner."""
    return glyph(36, lambda x, y: math.hypot(x - 23, y - 25) <= 19.5, cut=(lambda x, y: math.hypot(x - 32, y - 16) <= 16.5,))


def screen():
    """tv: a screen on its stand."""
    return glyph(36, outline(2, 8, 46, 37, 5, 3.4), lambda x, y: near_segment(x, y, (15, 42), (33, 42), 1.7))


def sliders():
    shapes = []
    for row, knob in ((12, 31), (24, 15), (36, 27)):
        shapes.append(lambda x, y, row=row: near_segment(x, y, (5, row), (43, row), 2.2))
        shapes.append(lambda x, y, row=row, knob=knob: math.hypot(x - knob, y - row) <= 5.6)
    return glyph(36, *shapes)


def speaker():
    """speaker.wave.2: a speaker cone and two arcs of sound."""
    def wave(radius):
        def covered(x, y):
            if abs(math.hypot(x - 21, y - 24) - radius) > 1.9:
                return False
            return abs(math.degrees(math.atan2(y - 24, x - 21))) <= 48
        return covered
    return glyph(36, lambda x, y: in_rounded_rect(x, y, 3, 17, 11, 31, 1.5),
                 lambda x, y: in_polygon(x, y, [(10, 17), (21, 8), (21, 40), (10, 31)]),
                 wave(9), wave(17))


def captions():
    """captions.bubble: a speech bubble outline holding two lines of text."""
    def bubble(x, y):
        return in_rounded_rect(x, y, 3, 7, 45, 37, 7) and not in_rounded_rect(x, y, 6.4, 10.4, 41.6, 33.6, 3.8)
    return glyph(36, bubble, lambda x, y: in_polygon(x, y, [(11, 35), (11, 44), (21, 35)]),
                 lambda x, y: near_segment(x, y, (13, 18), (21, 18), 1.8),
                 lambda x, y: near_segment(x, y, (26, 18), (35, 18), 1.8),
                 lambda x, y: near_segment(x, y, (13, 26), (29, 26), 1.8),
                 lambda x, y: near_segment(x, y, (34, 26), (35, 26), 1.8))


def outline(left, top, right, bottom, radius, stroke):
    """A rounded rectangle's outline, stroke design units wide."""
    return lambda x, y: (in_rounded_rect(x, y, left, top, right, bottom, radius)
                         and not in_rounded_rect(x, y, left + stroke, top + stroke, right - stroke,
                                                 bottom - stroke, max(radius - stroke, 0.5)))


def chart():
    """chart.bar: three outlined bars of rising height."""
    return glyph(36, outline(5, 26, 15, 43, 2.5, 3), outline(19, 8, 29, 43, 2.5, 3), outline(33, 17, 43, 43, 2.5, 3))


def stack_outline():
    """rectangle.stack: an outlined card with two narrower edges behind it."""
    return glyph(36, outline(5, 18, 43, 43, 5, 3),
                 lambda x, y: in_rounded_rect(x, y, 10, 11.5, 38, 14.5, 1.5),
                 lambda x, y: in_rounded_rect(x, y, 15, 5, 33, 8, 1.5))


def info_outline():
    """info.circle: a ring with the i inside."""
    return glyph(36, lambda x, y: abs(math.hypot(x - 24, y - 24) - 19.5) <= 1.7,
                 lambda x, y: in_rounded_rect(x, y, 22, 21, 26, 34, 1.6),
                 lambda x, y: math.hypot(x - 24, y - 15.5) <= 2.6)


def forward_end(size):
    """forward.end.fill: a triangle against a bar."""
    return glyph(size, lambda x, y: in_polygon(x, y, [(8, 8), (8, 40), (33, 24)]), lambda x, y: in_rounded_rect(x, y, 35, 8, 41, 40, 1.5))


def magnifier():
    """magnifyingglass: a ring and its handle."""
    return glyph(36, lambda x, y: abs(math.hypot(x - 20, y - 20) - 12.5) <= 2.6,
                 lambda x, y: near_segment(x, y, (29.5, 29.5), (41, 41), 3.2))


def cross():
    return glyph(36, lambda x, y: near_segment(x, y, (11, 11), (37, 37), 2.6), lambda x, y: near_segment(x, y, (37, 11), (11, 37), 2.6))


def seek(mirror):
    def flip(points):
        return [(GRID - px, py) for px, py in points] if mirror else points
    first, second = flip([(3, 9), (3, 39), (24, 24)]), flip([(24, 9), (24, 39), (45, 24)])
    return glyph(40, lambda x, y: in_polygon(x, y, first), lambda x, y: in_polygon(x, y, second), height=28)


def skip_end():
    return forward_end(30)


def check():
    return glyph(20, lambda x, y: near_polyline(x, y, [(7, 25), (18, 36), (41, 11)], 3.4))


def chevron(mirror=False, size=15):
    points = [(17, 6), (33, 24), (17, 42)]
    if mirror:
        points = [(GRID - px, py) for px, py in points]
    return glyph(size, lambda x, y: near_polyline(x, y, points, 4.2))


def warning():
    """exclamationmark.triangle.fill: a rounded triangle with the mark cut out."""
    def triangle(x, y):
        corners = [(24, 4), (45, 42), (3, 42)]
        return in_polygon(x, y, corners) or near_polyline(x, y, corners + corners[:1], 2.4)
    return glyph(40, triangle, cut=(lambda x, y: in_rounded_rect(x, y, 21.6, 15, 26.4, 31, 2.2),
                                    lambda x, y: math.hypot(x - 24, y - 36.5) <= 2.8))


def info():
    """info.circle.fill: a disc with the i cut out."""
    return glyph(40, lambda x, y: math.hypot(x - 24, y - 24) <= 22,
                 cut=(lambda x, y: in_rounded_rect(x, y, 21.5, 20, 26.5, 36, 2.2), lambda x, y: math.hypot(x - 24, y - 13.5) <= 3))


def keep_watching():
    """rectangle.inset.filled: an outlined frame with a filled panel inside."""
    def frame(x, y):
        return in_rounded_rect(x, y, 4, 9, 44, 39, 5) and not in_rounded_rect(x, y, 7.5, 12.5, 40.5, 35.5, 2.5)
    return glyph(30, frame, lambda x, y: in_rounded_rect(x, y, 11, 16, 37, 32, 2))


# --- Shapes ---------------------------------------------------------------------------


def rounded(radius, rings=(0, 1)):
    """rounded_<radius> 9-patches, FHD and HD: filled (ring 0) and as a 1 px outline."""
    for res in ("fhd", "hd"):
        r = radius if res == "fhd" else art.hd(radius)
        size = 2 * r + STRETCH
        for ring in rings:
            kind = "fill" if ring == 0 else "ring"
            yield f"rounded_{radius}_{kind}_{res}.9.png", art.nine_patch(art.shape_alpha(size, size, r, ring))


def capsule(height, rings=(0, 1)):
    """A capsule exactly height px tall: its radius is half the height less 1 px."""
    for res in ("fhd", "hd"):
        size = height if res == "fhd" else art.hd(height)
        radius = size // 2 - 1
        size = 2 * radius + STRETCH
        for ring in rings:
            kind = "fill" if ring == 0 else "ring"
            width = ring if ring <= 1 or res == "fhd" else art.hd(ring)
            yield f"capsule_{height}_{kind}_{res}.9.png", art.nine_patch(art.shape_alpha(size, size, radius, width))


def corner_frame(radius):
    """The corners outside a rounded rectangle, white, for tinting to the colour around it."""
    for res in ("fhd", "hd"):
        r = radius if res == "fhd" else art.hd(radius)
        size = 2 * r + STRETCH
        inside = art.shape_alpha(size, size, r)
        yield f"frame_{radius}_{res}.9.png", art.nine_patch([[1 - a for a in line] for line in inside])


def scrub_knob():
    """A 42 px white disc under an 8 px white 55% stroke centred on its edge: 50 px across."""
    size = 50
    disc = art.disc_alpha(size, 21)
    halo = art.disc_alpha(size, 25)
    return [[WHITE + (round(255 * max(d, 0.55 * h)),) for d, h in zip(dl, hl)] for dl, hl in zip(disc, halo)]


def plate(width, height, radius, first, last, waves=False):
    """White whose alpha runs from first at the top left to last at the bottom right."""
    shape = art.shape_alpha(width, height, radius)
    rows = []
    for y in range(height):
        row = []
        for x in range(width):
            along = (x * width + y * height) / (width ** 2 + height ** 2)
            alpha = first + (last - first) * along
            if waves:
                far = math.hypot(x - width * .43, y - height / 2)
                level = abs(math.atan2(y - height / 2, x - width * .43)) < math.radians(46)
                if level and any(abs(far - r) < 17 for r in (62, 128, 194)):
                    alpha += .12 * (1 - alpha)
            row.append(alpha * shape[y][x])
        rows.append(row)
    return art.rgba(rows, WHITE)


def controls_gradient():
    """Black, alpha = .94 * (1 - (1 - t)^3), t from top to bottom.

    Over the bottom 600 FHD px this reaches 72% at the series (y 710),
    76% at the title/tag (y 736), and 92% at the buttons (y 906). This keeps
    even the muted text readable on white video without a boxed backdrop.
    """
    return [[(0, 0, 0, round(255 * .94 * (1 - (1 - y / 255) ** 3)))] * 2 for y in range(256)]


def live_shade():
    """The live player's shade: clear at the top, 76% at 18% of its height, 92% at the bottom."""
    def alpha(t):
        return .76 * t / .18 if t < .18 else .76 + .16 * (t - .18) / .82
    return [[(0, 0, 0, round(255 * alpha(y / 255)))] * 2 for y in range(256)]


def images():
    yield from capsule(66)
    yield from capsule(74, rings=(0,))
    yield from capsule(58)
    yield from capsule(82, rings=(0,))
    yield from capsule(36, rings=(0,))
    yield from capsule(30, rings=(0,))
    yield from capsule(42, rings=(0,))
    yield from capsule(46)
    yield from capsule(62, rings=(0, 4))
    yield from capsule(84)
    yield from capsule(26, rings=(1,))
    yield from capsule(44, rings=(2,))
    for radius in (8, 10, 20):
        yield from rounded(radius, rings=(0,))
    yield from rounded(20, rings=(1,))
    yield from rounded(12, rings=(0,))
    yield from rounded(28)
    yield from corner_frame(14)
    yield from corner_frame(20)
    yield from corner_frame(22)
    yield "knob.png", art.rgba(art.disc_alpha(30, 15), WHITE)
    yield "knob_scrub.png", scrub_knob()
    yield "controls_gradient.png", controls_gradient()
    yield "live_shade.png", live_shade()
    yield "live_plate.png", plate(402, 226, 20, .90, .32)
    yield "live_hero_plate.png", plate(348, 196, 22, .72, .12, waves=True)
    yield "live_disc.png", art.rgba(art.disc_alpha(50, 25), WHITE)
    yield "play.png", play()
    yield "pause.png", pause()
    yield "skip_back.png", skip_arrow(False)
    yield "skip_forward.png", skip_arrow(True)
    yield "up_next.png", forward_end(36)
    yield "chapters.png", stack_outline()
    yield "info_row.png", info_outline()
    yield "playback.png", sliders()
    yield "audio.png", speaker()
    yield "subtitles.png", captions()
    yield "stats.png", chart()
    yield "search.png", magnifier()
    yield "channels.png", channel_list()
    yield "guide.png", schedule()
    yield "on_now.png", on_now()
    yield "collections.png", stack()
    yield "channel_up.png", channel_arrow(True)
    yield "channel_down.png", channel_arrow(False)
    yield "star.png", favorite()
    yield "star_outline.png", favorite_outline()
    yield "filter.png", filter_lines()
    yield "screen.png", screen()
    yield "moon.png", moon()
    yield "radio_waves.png", radio_waves()
    yield "close.png", cross()
    yield "seek_back.png", seek(True)
    yield "seek_forward.png", seek(False)
    yield "skip_end.png", skip_end()
    yield "check.png", check()
    yield "chevron.png", chevron()
    yield "warning.png", warning()
    yield "info.png", info()
    yield "keep_watching.png", keep_watching()
    yield "back.png", chevron(mirror=True, size=30)


def main():
    out = HERE.parent / "images" / "player"
    out.mkdir(parents=True, exist_ok=True)
    written = set()
    for name, rows in images():
        (out / name).write_bytes(art.png(rows))
        written.add(name)
        print(f"images/player/{name}  {len(rows[0])}x{len(rows)}")
    for stale in sorted(out.glob("*.png")):
        if stale.name not in written:
            stale.unlink()
            print(f"removed images/player/{stale.name}")


if __name__ == "__main__":
    main()
