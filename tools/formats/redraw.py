"""Redraw pictures that carry Japanese text from drawing instructions (text/en/pictures.txt), at build time.

Nothing cut from the game is stored: the letters come from the game's own LayoutFont.bffnt, read from the
player's dump when the mod is built, and every other pixel is drawn from the instruction (colours, outline).
The new picture keeps the original's size, format and header (bflim.encode), so the layout that shows it is
unchanged.

Instruction line: `<picture>.bflim|<settings>|<English>`, or for a HIP picture inside an FPAC pack
`<pack path under data_n3ds>/<picture>.hip|<settings>|<English>`; `\\n` is a line break. Settings, space separated:
  size=N             line height in pixels (the font's line is scaled to it); default: fills the box
  fill=RRGGBB        letter colour, or RRGGBB/RRGGBB for a top-to-bottom gradient; default ffffff
  outline=RRGGBB/N   outline colour and thickness in pixels; default none
  align=center|left|right  default center
  x=N y=N            move the text by N pixels
  spacing=N          add N font pixels between letters (negative: tighter; the font's Latin is wide)
  bold=N             thicken the letters by N pixels (the pictures' lettering is heavier than the font)
  clear=X,Y,W,H[,S][/v|/r]
                     keep the original picture (read from the dump at build time) and wipe its lettering inside
                     this rectangle, filling each row from the pixels just left and right of it; /v: each column
                     from the pixels just above and below; /r: each row with that row's ground colour (the most
                     common colour in the row, leaving out the grey, black and white lettering), for plates
                     whose colour changes only from top to bottom. S slants the rectangle: its bottom row is
                     moved S pixels right of its top row (for the slanted plates); /g: only the grey, black and
                     white pixels (black-and-white lettering on coloured art), each filled from the nearest
                     coloured or clear pixels left and right of it in its row; /w: the same for white and black
                     lettering over a photo with greys of its own (only near-white and near-black pixels and their
                     edge are wiped; a row with nothing to fill from takes the row above); /k: only black lettering and its grey edge, a full row again from the row above
                     (black letters on a white ground); /b: as /r, but dark pixels never count as the
                     ground (light plates whose lettering was dense and dark-edged); /t: made clear (lettering on no
                     ground, such as the button hints). Several separated by `;`
  box=X,Y,W,H        lay the text out inside this rectangle instead of the whole picture
Several lines for one picture are drawn in turn, each over the result of the one before (a picture holding
several labels: give each its own clear= and box=).
Text wider than the box is squeezed sideways to fit, as the game's own layouts do with long labels.
"""
import math
import re

SETTINGS = ('size', 'fill', 'outline', 'align', 'x', 'y', 'spacing', 'bold', 'clear', 'box')


def read_table(path):
    out = {}
    with open(path, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            line = line.rstrip('\n')
            if not line or line.startswith('#'):
                continue
            m = re.match(r'((?:[\w.-]+/)*[\w.-]+\.(?:bflim|hip))\|([^|]*)\|(.*)$', line)
            if not m:
                raise SystemExit('%s:%d: expected <picture>.bflim|<settings>|<English>' % (path, n))
            sets = {}
            for kv in m.group(2).split():
                k, _, v = kv.partition('=')
                if k not in SETTINGS:
                    raise SystemExit('%s:%d: unknown setting %r' % (path, n, k))
                sets[k] = v
            out.setdefault(m.group(1), []).append((sets, m.group(3).replace('\\n', '\n')))
    return out


def _colour(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def _coverage(glyphs, text, spacing=0):
    """The text at the font's own size, lines centred: (width, height, rows of 0-1 floats)."""
    lf = glyphs.info['line_feed']
    lines = text.split('\n')
    placed, widths = [], []
    for li, line in enumerate(lines):
        pen = 0
        for ch in line:
            left, adv, gw, gh, cells = glyphs.glyph(ch) or glyphs.glyph('?')
            placed.append((li, int(round(pen + left)), gw, gh, cells))
            pen += adv + spacing
        widths.append(pen - spacing if line else 0)
    w, h = int(math.ceil(max(widths))), lf * len(lines)
    cov = [[0.0] * w for _ in range(h)]
    for li, x, gw, gh, cells in placed:
        dx = int((w - widths[li]) // 2)
        for yy in range(gh):
            Y = li * lf + yy
            for xx in range(gw):
                X = x + dx + xx
                if 0 <= X < w and Y < h:
                    cov[Y][X] = max(cov[Y][X], cells[yy][xx] / 255.0)
    return w, h, cov


def _sample(cov, w, h, fx, fy):
    x0, y0 = int(math.floor(fx)), int(math.floor(fy))
    ax, ay = fx - x0, fy - y0
    v = 0.0
    for dy, wy in ((0, 1 - ay), (1, ay)):
        Y = y0 + dy
        if not 0 <= Y < h:
            continue
        for dx, wx in ((0, 1 - ax), (1, ax)):
            X = x0 + dx
            if 0 <= X < w:
                v += cov[Y][X] * wx * wy
    return v


def _dilate(cov, width, height, radius):
    r = int(math.ceil(radius))
    disc = [(dx, dy, max(0.0, min(1.0, radius + 0.5 - math.hypot(dx, dy))))
            for dy in range(-r, r + 1) for dx in range(-r, r + 1)]
    disc = [d for d in disc if d[2] > 0]
    out = [[0.0] * width for _ in range(height)]
    for Y in range(height):
        for X in range(width):
            best = 0.0
            for dx, dy, k in disc:
                XX, YY = X + dx, Y + dy
                if 0 <= XX < width and 0 <= YY < height:
                    v = cov[YY][XX] * k
                    if v > best:
                        best = v
            out[Y][X] = best
    return out


def _rects(s):
    out = []
    for part in s.split(';'):
        part, _, mode = part.partition('/')
        v = [int(n) for n in part.split(',')]
        smooth = len(mode) > 1 and mode.endswith('s')  # e.g. /ws: wipe, then smooth what was wiped
        out.append((v[0], v[1], v[2], v[3], v[4] if len(v) > 4 else 0, mode[:-1] if smooth else mode, smooth))
    return out


def clear(base, width, height, rects, wiped=None):
    """Wipe the rectangles of RGBA `base` by filling from the pixels around them."""
    if any(r[6] for r in rects):
        cur = bytes(base)
        for r in rects:
            got = []
            nxt = clear(cur, width, height, [r[:6] + (False,)], got)
            cur = _smooth(got, nxt, width, height) if r[6] else nxt
        return cur
    px = bytearray(base)

    def get(X, Y):
        X, Y = min(max(X, 0), width - 1), min(max(Y, 0), height - 1)
        o = (Y * width + X) * 4
        return px[o:o + 4]

    for x, y, w, h, slant, mode, _ in rects:
        if mode == 't':
            for Y in range(max(y, 0), min(y + h, height)):
                for X in range(max(x, 0), min(x + w, width)):
                    o = (Y * width + X) * 4
                    px[o:o + 4] = bytes(4)
            continue
        if mode in ('g', 'e', 'w', 'k'):
            for Y in range(max(y, 0), min(y + h, height)):
                sh = int(round(slant * (Y - y) / float(max(h - 1, 1))))
                x0, x1 = max(x + sh, 0), min(x + w + sh, width)
                row = [bytes(get(X, Y)) for X in range(x0, x1)]
                if mode in ('g', 'e'):
                    art = [p[3] < 100 or max(p[:3]) - min(p[:3]) > 70 for p in row]
                    if mode == 'e':  # keep the picture's own white rim: light pixels near its clear edge
                        art = [art[i] or (min(row[i][:3]) > 150 and any(base[((min(max(Y + dy, 0), height - 1)) * width
                               + min(max(x0 + i + dx, 0), width - 1)) * 4 + 3] < 100
                               for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)))
                               for i in range(len(row))]
                elif mode == 'k':
                    art = [not (p[3] >= 100 and (max(p[:3]) < 90 or (max(p[:3]) - min(p[:3]) < 40 and max(p[:3]) < 190)))
                           for p in row]
                else:
                    ink = [p[3] >= 100 and (max(p[:3]) - min(p[:3]) < 40 or max(p[:3]) < 70)
                           for p in row]
                    art = [not (ink[i] or (i > 0 and ink[i - 1]) or (i + 1 < len(row) and ink[i + 1]))
                           for i in range(len(row))]
                for i in range(len(row)):
                    if art[i]:
                        continue
                    l = next((j for j in range(i - 1, -1, -1) if art[j]), None)
                    r = next((j for j in range(i + 1, len(row)) if art[j]), None)
                    if l is None and r is None:
                        col = bytes(get(x0 + i, Y - 1)) if mode in ('w', 'k') and Y > 0 else bytes(4)
                    elif l is None or r is None:
                        col = row[l if r is None else r]
                    elif row[l][3] < 100 or row[r][3] < 100:  # next to clear ground: take the nearer, no blend
                        col = row[l if i - l <= r - i else r]
                    else:
                        t = (i - l) / float(r - l)
                        col = bytes(int(round(row[l][k] + (row[r][k] - row[l][k]) * t)) for k in range(4))
                    o = (Y * width + x0 + i) * 4
                    px[o:o + 4] = col
                    if wiped is not None:
                        wiped.append(Y * width + x0 + i)
            continue
        if slant or mode in ('r', 'b'):
            ys = range(max(y, 0), min(y + h, height))
            spans = {}
            for Y in ys:
                sh = int(round(slant * (Y - y) / float(max(h - 1, 1))))
                spans[Y] = (max(x + sh, 0), min(x + w + sh, width))
            if mode in ('r', 'b'):
                # a row's ground colour, then the median of it and its neighbours (a row thick with lettering
                # can come out dark on its own)
                g = {Y: _ground([bytes(get(X, Y)) for X in range(*spans[Y])], mode == 'b') for Y in ys}
                ground = {}
                for Y in ys:
                    near = [g[k] for k in (Y - 1, Y, Y + 1) if k in g]
                    ground[Y] = bytes(sorted(c[i] for c in near)[len(near) // 2] for i in range(4))
            for Y in ys:
                x0, x1 = spans[Y]
                if mode in ('r', 'b'):
                    col = ground[Y]
                    for X in range(x0, x1):
                        o = (Y * width + X) * 4
                        px[o:o + 4] = col
                        if wiped is not None:
                            wiped.append(Y * width + X)
                else:
                    a, b = get(x0 - 1, Y), get(x1, Y)
                    for X in range(x0, x1):
                        t = (X - x0 + 1) / float(x1 - x0 + 1)
                        o = (Y * width + X) * 4
                        px[o:o + 4] = bytes(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))
            continue
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, width), min(y + h, height)
        if mode == 'v':
            for X in range(x0, x1):
                a, b = get(X, y0 - 1), get(X, y1)
                for Y in range(y0, y1):
                    t = (Y - y0 + 1) / float(y1 - y0 + 1)
                    o = (Y * width + X) * 4
                    px[o:o + 4] = bytes(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))
        else:
            for Y in range(y0, y1):
                a, b = get(x0 - 1, Y), get(x1, Y)
                for X in range(x0, x1):
                    t = (X - x0 + 1) / float(x1 - x0 + 1)
                    o = (Y * width + X) * 4
                    px[o:o + 4] = bytes(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))
    return bytes(px)


def _smooth(wiped, after, width, height, rounds=60):
    """Even out the pixels a wipe filled (fills made row by row leave streaks): each changed opaque pixel
    becomes, again and again, the average of its opaque neighbours, so the fill blends with what is around it."""
    px = bytearray(after)
    todo = [i for i in wiped if px[i * 4 + 3] >= 100]
    for _ in range(rounds):
        for i in todo:
            X, Y = i % width, i // width
            acc = [0, 0, 0]
            n = 0
            for j in ((i - 1) if X > 0 else -1, (i + 1) if X + 1 < width else -1,
                      (i - width) if Y > 0 else -1, (i + width) if Y + 1 < height else -1):
                if j >= 0 and px[j * 4 + 3] >= 100:
                    o = j * 4
                    acc[0] += px[o]; acc[1] += px[o + 1]; acc[2] += px[o + 2]
                    n += 1
            if n:
                o = i * 4
                px[o] = (acc[0] + n // 2) // n; px[o + 1] = (acc[1] + n // 2) // n; px[o + 2] = (acc[2] + n // 2) // n
    return bytes(px)


def _ground(row, no_dark=False):
    """The ground colour of a row of RGBA pixels: the average of the most common colour (quantised), leaving out
    grey, black and white pixels (the lettering and its outline) when anything else is left; on a white
    plate, the light pixels. no_dark (/b): also leave out dark pixels (dark navy edges of dense lettering)."""
    if no_dark:
        row = [p for p in row if max(p[:3]) >= 160] or row
    keep = ([p for p in row if p[3] > 128 and max(p[:3]) - min(p[:3]) > 60]
            or [p for p in row if p[3] > 128 and sum(p[:3]) > 450] or row)
    bins = {}
    for p in keep:
        bins.setdefault((p[0] >> 4, p[1] >> 4, p[2] >> 4), []).append(p)
    best = max(bins.values(), key=len)
    return bytes(int(round(sum(p[i] for p in best) / float(len(best)))) for i in range(4))


def needs_base(sets):
    """True when an instruction (one settings dict, or a picture's list of (settings, text)) keeps the original."""
    if isinstance(sets, list):
        return any('clear' in s for s, _ in sets)
    return 'clear' in sets


def render_all(glyphs, width, height, items, base=None):
    """Draw a picture's instructions in turn; the first on a clear ground unless it wipes the original."""
    out = None
    for i, (sets, text) in enumerate(items):
        out = render(glyphs, width, height, sets, text, base if i == 0 else out, over=i > 0)
    return out


def render(glyphs, width, height, sets, text, base=None, over=False):
    """Return RGBA bytes, width x height, top row first. `base` (the original picture's RGBA) is needed when the
    instruction has `clear`; the text is then drawn over the wiped original."""
    full_w, full_h = width, height
    bx, by = 0, 0
    if 'box' in sets:
        bx, by, width, height = (int(v) for v in sets['box'].split(','))
    lines = text.count('\n') + 1
    lf = glyphs.info['line_feed']
    outline = sets.get('outline')
    ocol, ow = ((_colour(outline.split('/')[0]), float(outline.split('/')[1])) if outline else ((0, 0, 0), 0.0))
    size = float(sets['size']) if 'size' in sets else (height - 2 * ow) / lines
    sy = size / lf
    sw_, sh_, cov = _coverage(glyphs, text, float(sets.get('spacing', 0)))
    sx = sy
    room = width - 2 * (ow + float(sets.get('bold', 0))) - 2
    if sw_ * sx > room:
        sx = room / float(sw_)
    tw, th = sw_ * sx, sh_ * sy
    align = sets.get('align', 'center')
    ox = ow + 1 if align == 'left' else (width - tw - ow - 1 if align == 'right' else (width - tw) / 2.0)
    oy = (height - th) / 2.0
    ox += float(sets.get('x', 0))
    oy += float(sets.get('y', 0))

    fill = [[0.0] * width for _ in range(height)]
    for Y in range(height):
        for X in range(width):
            acc = 0.0
            for j in range(4):
                py = (Y + (j + 0.5) / 4 - oy) / sy
                if not -1 <= py <= sh_:
                    continue
                for i in range(4):
                    px = (X + (i + 0.5) / 4 - ox) / sx
                    if -1 <= px <= sw_:
                        acc += _sample(cov, sw_, sh_, px - 0.5, py - 0.5)
            fill[Y][X] = min(1.0, acc / 16)

    bold = float(sets.get('bold', 0))
    if bold > 0:
        fill = _dilate(fill, width, height, bold)
    edge = _dilate(fill, width, height, ow) if ow > 0 else None

    f = sets.get('fill', 'ffffff').split('/')
    top, bottom = _colour(f[0]), _colour(f[-1])
    if needs_base(sets):
        if base is None:
            raise ValueError('clear= needs the original picture')
        out = bytearray(clear(base, full_w, full_h, _rects(sets['clear'])))
    elif over:
        out = bytearray(base)
    else:
        out = bytearray(full_w * full_h * 4)
    for Y in range(height):
        t = min(1.0, max(0.0, (Y - oy) / th)) if th > 1 else 0.0
        col = [top[i] + (bottom[i] - top[i]) * t for i in range(3)]
        for X in range(width):
            a1 = min(1.0, fill[Y][X] * 1.5)
            a0 = min(1.0, edge[Y][X] * 2.5) if edge else 0.0  # a solid outline: thin strokes never reach full cover
            a = a1 + a0 * (1 - a1)
            if a <= 0:
                continue
            rgb = [(col[i] * a1 + ocol[i] * a0 * (1 - a1)) / a for i in range(3)]
            FX, FY = X + bx, Y + by
            if not (0 <= FX < full_w and 0 <= FY < full_h):
                continue
            o = (FY * full_w + FX) * 4
            ba = out[o + 3] / 255.0
            na = a + ba * (1 - a)
            rgb = [(rgb[i] * a + out[o + i] * ba * (1 - a)) / na for i in range(3)]
            out[o:o + 4] = bytes((int(round(rgb[0])), int(round(rgb[1])), int(round(rgb[2])), int(round(na * 255))))
    return bytes(out)
