"""
xmas.py - świąteczne ekrany dashboardu (zakładka ŚWIĘTA).

Ten sam interfejs co layouts.py: draw(surf, d, now, dt), d = DashView.
Statyczne tła są renderowane raz (cached_bg), co klatkę rysuje się tylko ruch.
"""
import colorsys
import math
import random

import pygame

from layouts import (cached_bg, clamp, delta_color, fmt_clock, fmt_delta, fmt_int, fmt_lap,
                     fmt_short, glow_text, radial_fill, rpm_heat, state, text, vgradient)
from themes import arc_poly, finalize, get_font, lerp

SNOW = (246, 250, 255)
SNOW_SH = (190, 205, 228)
XRED = (215, 25, 35)
XGREEN = (40, 200, 70)
GOLD = (255, 200, 60)
BULBS = [(255, 45, 45), (40, 220, 90), (255, 200, 40), (60, 140, 255), (255, 110, 220)]


# ---------------------------------------------------------------------------
# Wspólne elementy
# ---------------------------------------------------------------------------
def snow_update(st, key, w, h, dt, n, wind, box=None):
    """Płatki śniegu; wiatr (0..1) zwiewa je w bok - im szybciej płyniesz, tym bardziej."""
    box = box or (0, 0, w, h)
    flakes = st.get(key)
    if flakes is None:
        rnd = random.Random(len(key) * 7 + n)
        flakes = [[rnd.uniform(box[0], box[0] + box[2]), rnd.uniform(box[1], box[1] + box[3]),
                   rnd.uniform(0.8, 3.2) * h / 480, rnd.uniform(0.6, 1.4), rnd.uniform(0, 6.3)] for _ in range(n)]
        st[key] = flakes
    for f in flakes:
        f[4] += dt * 1.7
        f[1] += dt * h * 0.07 * f[3] * (0.6 + f[2] / 3)
        f[0] += dt * (wind * w * 0.6 * f[3] + math.sin(f[4]) * w * 0.012)
        if f[1] > box[1] + box[3]:
            f[1] = box[1] - 5
            f[0] = random.uniform(box[0], box[0] + box[2])
        if f[0] > box[0] + box[2] + 5:
            f[0] = box[0] - 5
        elif f[0] < box[0] - 5:
            f[0] = box[0] + box[2] + 5
    return flakes


def snow_draw(s, flakes, color=SNOW):
    for x, y, r, _, _ in flakes:
        pygame.draw.circle(s, color, (int(x), int(y)), max(1, int(r)))


def snow_cap(b, x0, x1, y, thick, seed, icicles=True):
    """Czapa śniegu na górnej krawędzi (x0..x1, y) + sople."""
    rnd = random.Random(seed)
    x = x0
    while x < x1:
        r = rnd.uniform(0.5, 1.0) * thick
        pygame.draw.circle(b, SNOW_SH, (int(x), int(y + thick * 0.15)), int(r))
        pygame.draw.circle(b, SNOW, (int(x), int(y - thick * 0.05)), int(r * 0.92))
        x += r * 0.9
    pygame.draw.rect(b, SNOW, (x0, y - thick * 0.3, x1 - x0, thick * 0.45))
    if icicles:
        x = x0 + thick
        while x < x1 - thick:
            L = rnd.uniform(0.4, 1.6) * thick
            wdt = rnd.uniform(0.25, 0.45) * thick
            pygame.draw.polygon(b, (215, 235, 255), [(x - wdt, y + thick * 0.1), (x + wdt, y + thick * 0.1), (x, y + L)])
            pygame.draw.line(b, (255, 255, 255), (x - wdt * 0.3, y + thick * 0.15), (x, y + L * 0.8), 1)
            x += rnd.uniform(1.2, 3.5) * thick


def panel(b, rect, seed, accent=XRED, cap=True):
    """Ścięty panel z czerwoną obwódką, przysypany śniegiem."""
    x, y, w, h = rect
    c = int(min(w, h) * 0.18)
    pts = [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h),
           (x + c, y + h), (x, y + h - c), (x, y + c)]
    pygame.draw.polygon(b, lerp(accent, (0, 0, 0), 0.6), [(px + 3, py + 4) for px, py in pts])
    pygame.draw.polygon(b, (14, 14, 20), pts)
    pygame.draw.polygon(b, accent, pts, max(2, int(min(w, h) * 0.03)))
    pygame.draw.line(b, (40, 40, 52), (x + c, y + h * 0.12), (x + w - c, y + h * 0.12), 1)
    if cap:
        snow_cap(b, x + c * 0.6, x + w - c * 0.4, y, max(5, int(min(w, h) * 0.09)), seed)


def santa_hat(size):
    s = pygame.Surface((int(size * 1.25), int(size)), pygame.SRCALPHA)
    u = size

    def P(px, py):
        return (px * u, py * u)

    cone = [P(0.10, 0.80), P(0.20, 0.45), P(0.38, 0.18), P(0.60, 0.08), P(0.82, 0.16), P(0.98, 0.34),
            P(1.06, 0.52), P(0.98, 0.50), P(0.86, 0.36), P(0.78, 0.40), P(0.92, 0.80)]
    pygame.draw.polygon(s, (130, 10, 18), [(x + 4, y + 4) for x, y in cone])
    pygame.draw.polygon(s, (205, 22, 32), cone)
    pygame.draw.polygon(s, (240, 60, 60), [P(0.24, 0.62), P(0.33, 0.34), P(0.48, 0.18), P(0.40, 0.36), P(0.34, 0.62)])
    pygame.draw.polygon(s, (160, 15, 25), [P(0.70, 0.78), P(0.74, 0.42), P(0.86, 0.36), P(0.90, 0.80)])
    rnd = random.Random(3)
    x = 0.05
    while x < 1.0:
        r = rnd.uniform(0.07, 0.10)
        pygame.draw.circle(s, SNOW_SH, (int(x * u), int(0.84 * u)), int(r * u))
        pygame.draw.circle(s, SNOW, (int(x * u), int(0.81 * u)), int(r * u * 0.92))
        x += 0.06
    for dx, dy, r in ((0, 0, 0.12), (-0.06, 0.04, 0.08), (0.06, 0.05, 0.08), (0.02, -0.06, 0.07)):
        pygame.draw.circle(s, SNOW_SH, (int((1.08 + dx) * u), int((0.56 + dy) * u + 2)), int(r * u))
        pygame.draw.circle(s, SNOW, (int((1.08 + dx) * u), int((0.55 + dy) * u)), int(r * u * 0.92))
    return s


def pine(b, x, base, height, color=(18, 60, 34), snow=True):
    tiers = 4
    for i in range(tiers):
        tw = height * (0.62 - i * 0.12)
        ty = base - height * (0.12 + i * 0.22)
        top = ty - height * 0.34
        pygame.draw.polygon(b, color, [(x - tw / 2, ty), (x + tw / 2, ty), (x, top)])
        if snow:
            pygame.draw.polygon(b, SNOW, [(x - tw / 2, ty), (x - tw / 4, ty - height * 0.05), (x, ty - height * 0.02),
                                          (x + tw / 4, ty - height * 0.05), (x + tw / 2, ty), (x, ty - height * 0.01)])
    pygame.draw.rect(b, (60, 35, 20), (x - height * 0.04, base - height * 0.12, height * 0.08, height * 0.12))


def moon(b, c, r):
    for k, m in ((0.06, 1.9), (0.12, 1.5), (0.25, 1.2)):
        pygame.draw.circle(b, lerp(b.get_at((int(c[0]), max(0, int(c[1] - r * 2))))[:3], (255, 240, 200), k), c, int(r * m))
    pygame.draw.circle(b, (252, 244, 215), c, int(r))
    rnd = random.Random(8)
    for _ in range(7):
        a, rr = rnd.uniform(0, 6.28), rnd.uniform(0, 0.7)
        pygame.draw.circle(b, (225, 215, 185), (int(c[0] + math.cos(a) * rr * r), int(c[1] + math.sin(a) * rr * r)), int(r * rnd.uniform(0.07, 0.18)))


def stars(b, w, h, n, seed, ymax=1.0):
    rnd = random.Random(seed)
    for _ in range(n):
        v = rnd.randint(120, 255)
        b.set_at((rnd.randrange(w), rnd.randrange(int(h * ymax))), (v, v, min(255, v + 20)))


def gift(b, rect, col, ribbon):
    x, y, w, h = [int(v) for v in rect]
    pygame.draw.rect(b, lerp(col, (0, 0, 0), 0.4), (x + 3, y + 4, w, h))
    pygame.draw.rect(b, col, (x, y, w, h))
    pygame.draw.rect(b, lerp(col, (255, 255, 255), 0.15), (x - 3, y, w + 6, h * 0.18))
    pygame.draw.rect(b, ribbon, (x + w * 0.44, y, w * 0.12, h))
    pygame.draw.rect(b, ribbon, (x - 3, y + h * 0.05, w + 6, h * 0.08))
    bx, by = x + w / 2, y
    pygame.draw.ellipse(b, ribbon, (bx - w * 0.28, by - h * 0.18, w * 0.26, h * 0.2))
    pygame.draw.ellipse(b, ribbon, (bx + w * 0.02, by - h * 0.18, w * 0.26, h * 0.2))
    pygame.draw.circle(b, lerp(ribbon, (0, 0, 0), 0.25), (int(bx), int(by - h * 0.04)), max(2, int(h * 0.06)))


def sleigh_sprite(hgt):
    """Sanie z Mikołajem i 4 reniferami (sprite, rysowany raz)."""
    w = int(hgt * 5.2)
    s = pygame.Surface((w, int(hgt * 1.15)), pygame.SRCALPHA)
    u = hgt
    brown, dark, ant = (125, 72, 38), (90, 50, 25), (205, 170, 120)
    for i in range(4):
        x0 = u * (2.05 + i * 0.78)
        by = u * 0.52 - i * u * 0.04
        legs = [(-0.22, 0.25, -0.38, 0.52), (-0.12, 0.25, -0.02, 0.55), (0.14, 0.24, 0.30, 0.48), (0.22, 0.22, 0.42, 0.40)]
        for lx0, ly0, lx1, ly1 in legs:
            pygame.draw.line(s, dark, (x0 + lx0 * u, by + ly0 * u * 0.6), (x0 + lx1 * u, by + ly1 * u * 0.6), max(2, int(u * 0.05)))
        pygame.draw.ellipse(s, brown, (x0 - u * 0.30, by - u * 0.04, u * 0.62, u * 0.26))
        pygame.draw.line(s, brown, (x0 + u * 0.24, by + u * 0.05), (x0 + u * 0.36, by - u * 0.18), max(3, int(u * 0.09)))
        pygame.draw.ellipse(s, brown, (x0 + u * 0.30, by - u * 0.28, u * 0.22, u * 0.13))
        for a0, a1 in ((0.0, -0.45), (0.12, -0.40)):
            ax = x0 + u * (0.34 + a0)
            pygame.draw.line(s, ant, (ax, by - u * 0.26), (ax - u * 0.06, by + a1 * u), 2)
            pygame.draw.line(s, ant, (ax - u * 0.03, by - u * 0.33), (ax + u * 0.05, by - u * 0.40), 2)
        pygame.draw.circle(s, GOLD, (int(x0 + u * 0.18), int(by + u * 0.03)), max(2, int(u * 0.04)))
    pygame.draw.line(s, GOLD, (u * 1.55, u * 0.62), (u * 4.55, u * 0.42), 1)
    # sanie
    body = [(u * 0.15, u * 0.55), (u * 1.65, u * 0.55), (u * 1.80, u * 0.38), (u * 1.62, u * 0.40),
            (u * 1.45, u * 0.78), (u * 0.30, u * 0.78), (u * 0.05, u * 0.42)]
    pygame.draw.polygon(s, (170, 15, 25), body)
    pygame.draw.polygon(s, GOLD, body, max(2, int(u * 0.04)))
    pygame.draw.arc(s, GOLD, (u * 0.05, u * 0.80, u * 1.9, u * 0.28), math.pi, 2 * math.pi, max(2, int(u * 0.05)))
    pygame.draw.circle(s, (130, 80, 40), (int(u * 0.45), int(u * 0.42)), int(u * 0.22))
    pygame.draw.circle(s, (205, 22, 32), (int(u * 1.0), int(u * 0.40)), int(u * 0.24))
    pygame.draw.circle(s, (250, 210, 180), (int(u * 1.08), int(u * 0.14)), int(u * 0.11))
    pygame.draw.circle(s, SNOW, (int(u * 1.08), int(u * 0.24)), int(u * 0.11))
    pygame.draw.polygon(s, (205, 22, 32), [(u * 0.96, u * 0.08), (u * 1.22, u * 0.06), (u * 1.0, -u * 0.12)])
    pygame.draw.circle(s, SNOW, (int(u * 1.0), int(u * 0.0)), max(2, int(u * 0.05)))
    pygame.draw.line(s, SNOW, (u * 0.93, u * 0.08), (u * 1.24, u * 0.06), max(2, int(u * 0.05)))
    return finalize(s)


class Garland:
    """Girlanda lampek przez całą szerokość - działa też jako shift-light."""

    def __init__(self, w, y0, sag, swags=4, per_swag=7):
        self.wires, self.bulbs = [], []
        seg = w / swags
        for k in range(swags):
            pts = []
            for i in range(21):
                t = i / 20
                pts.append((k * seg + t * seg, y0 + sag * 4 * t * (1 - t)))
            self.wires.append(pts)
            for i in range(per_swag):
                t = (i + 0.5) / per_swag
                self.bulbs.append((k * seg + t * seg, y0 + sag * 4 * t * (1 - t)))
        self.r = max(3, int(sag * 0.28))

    def draw_wire(self, b):
        for pts in self.wires:
            pygame.draw.lines(b, (20, 50, 25), False, pts, 3)
            pygame.draw.lines(b, (60, 110, 50), False, pts, 1)

    def draw(self, s, d, now, bg=(12, 14, 34)):
        n = len(self.bulbs)
        f = d.rpm_frac
        lit = max(0.0, (f - 0.45) / 0.53) * n
        flash = f >= 0.98 and int(now * 10) % 2 == 0
        for i, (x, y) in enumerate(self.bulbs):
            col = BULBS[i % len(BULBS)]
            if f >= 0.98:
                k = 1.0 if flash else 0.25
                col = (255, 255, 230) if flash else col
            elif i < lit:
                k = 1.0
            else:
                k = 0.25 + 0.30 * (0.5 + 0.5 * math.sin(now * 2.2 + i * 1.7))
            c = lerp(bg, col, k)
            if k > 0.6:
                pygame.draw.circle(s, lerp(bg, col, 0.25), (int(x), int(y + self.r * 1.4)), int(self.r * 2.3))
            pygame.draw.rect(s, (60, 70, 55), (x - self.r * 0.4, y, self.r * 0.8, self.r * 0.7))
            pygame.draw.ellipse(s, c, (x - self.r * 0.75, y + self.r * 0.5, self.r * 1.5, self.r * 2.0))
            if k > 0.6:
                pygame.draw.circle(s, lerp(c, (255, 255, 255), 0.6), (int(x - self.r * 0.2), int(y + self.r * 1.1)), max(1, self.r // 3))


def icon_flag(b, x, y, sz):
    c = sz / 4
    for i in range(4):
        for j in range(3):
            pygame.draw.rect(b, (240, 240, 240) if (i + j) % 2 else (20, 20, 20), (x + i * c, y + j * c, c, c))
    pygame.draw.line(b, (200, 200, 200), (x, y), (x, y + sz * 1.1), 2)


def icon_watch(b, x, y, sz):
    c = (int(x + sz / 2), int(y + sz / 2 + sz * 0.08))
    pygame.draw.circle(b, (235, 235, 235), c, int(sz * 0.45), 2)
    pygame.draw.line(b, (235, 235, 235), c, (c[0] + sz * 0.18, c[1] - sz * 0.18), 2)
    pygame.draw.rect(b, (235, 235, 235), (c[0] - sz * 0.08, y - sz * 0.05, sz * 0.16, sz * 0.1))


def icon_loop(b, x, y, sz):
    r = pygame.Rect(x, y, sz, sz)
    pygame.draw.arc(b, (235, 235, 235), r, 0.3, 2.8, 2)
    pygame.draw.arc(b, (235, 235, 235), r, 3.4, 5.9, 2)
    pygame.draw.polygon(b, (235, 235, 235), [(x + sz * 0.92, y + sz * 0.25), (x + sz * 1.05, y + sz * 0.5), (x + sz * 0.75, y + sz * 0.45)])
    pygame.draw.polygon(b, (235, 235, 235), [(x + sz * 0.08, y + sz * 0.75), (x - sz * 0.05, y + sz * 0.5), (x + sz * 0.25, y + sz * 0.55)])


def gauge_color(frac, red_frac):
    """Kolor łuku obrotomierza: zielony -> żółty -> pomarańczowy -> czerwony przy redline."""
    if frac >= red_frac:
        return (235, 30, 30)
    t = frac / max(0.01, red_frac)
    if t < 0.5:
        return lerp((40, 210, 60), (230, 220, 40), t / 0.5)
    return lerp((230, 220, 40), (255, 110, 20), (t - 0.5) / 0.5)


# ---------------------------------------------------------------------------
# 1. MIKOŁAJ - wersja z grafik inspiracji
# ---------------------------------------------------------------------------
def draw_santa(s, d, now, dt):
    w, h = s.get_size()
    R = int(min(h * 0.315, w * 0.215))
    cx, cy = int(w * 0.255), int(h * 0.505)
    sp = pygame.Rect(int(w * 0.555), int(h * 0.20), int(w * 0.415), int(h * 0.20))
    tp = pygame.Rect(int(w * 0.50), int(h * 0.45), int(w * 0.47), int(h * 0.33))
    split = tp.x + int(tp.w * 0.66)
    strip_y, strip_h = int(h * 0.835), int(h * 0.145)
    n_strip = 4
    sw = (w - int(w * 0.04) - (n_strip - 1) * int(w * 0.012)) // n_strip
    strips = [pygame.Rect(int(w * 0.02) + i * (sw + int(w * 0.012)), strip_y, sw, strip_h) for i in range(n_strip)]
    red_frac = clamp(d.redline / d.rpm_max, 0, 1) if d.rpm_max else 0.85
    st = state("santa", (w, h))
    if "garland" not in st:
        st["garland"] = Garland(w, int(h * 0.0), int(h * 0.06), 4, 7)
        st["sleigh"] = sleigh_sprite(int(h * 0.075))
        st["sx"] = -w * 0.2
        st["trail"] = []

    def bg(b, w, h):
        vgradient(b, (0, 0, w, h), (8, 10, 32), (36, 30, 70))
        stars(b, w, h, int(w * h / 2500), 4, 0.6)
        moon(b, (int(w * 0.87), int(h * 0.15)), int(h * 0.085))
        for i in range(9):
            pine(b, w * (0.50 + i * 0.065), h * 0.86, h * (0.20 + 0.06 * (i % 3)), (16, 52, 32))
        pygame.draw.ellipse(b, SNOW_SH, (-w * 0.1, h * 0.78, w * 1.2, h * 0.5))
        pygame.draw.ellipse(b, SNOW, (-w * 0.1, h * 0.80, w * 1.2, h * 0.5))
        st["garland"].draw_wire(b)
        # obrotomierz
        pygame.draw.circle(b, (110, 10, 15), (cx, cy), int(R * 1.07))
        pygame.draw.circle(b, (40, 40, 46), (cx, cy), int(R * 1.04))
        radial_fill(b, (cx, cy), R, (30, 30, 36), (10, 10, 14), 3)
        nseg = 72
        for i in range(nseg):
            f0, f1 = i / nseg, (i + 1) / nseg
            arc_poly(b, gauge_color((f0 + f1) / 2, red_frac), (cx, cy), R * 0.86, R * 0.97, f0, f1 + 0.002)
        n = max(1, int(round(d.rpm_max / d.rpm_step)))
        for i in range(n * 4 + 1):
            f = i / (n * 4)
            a = math.radians(135 + f * 270)
            major = i % 4 == 0
            r0 = R * (0.80 if major else 0.88)
            pygame.draw.line(b, (245, 245, 245), (cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                             (cx + math.cos(a) * R * 0.97, cy + math.sin(a) * R * 0.97), 4 if major else 2)
            if major:
                text(b, str(int(round(f * d.rpm_max / 1000))), "condi", R * 0.15,
                     (255, 90, 80) if f >= red_frac else (245, 245, 245),
                     (cx + math.cos(a) * R * 0.66, cy + math.sin(a) * R * 0.66))
        text(b, "RPM", "condi", R * 0.13, (245, 245, 245), (cx, cy - R * 0.38))
        text(b, "x1000", "condi", R * 0.08, (200, 200, 205), (cx, cy - R * 0.26))
        rnd = random.Random(5)
        for k in range(26):   # śnieg na górze tarczy
            a = math.radians(195 + k * 4.6)
            rr = R * 1.05
            pygame.draw.circle(b, SNOW, (int(cx + math.cos(a) * rr), int(cy + math.sin(a) * rr)), int(R * rnd.uniform(0.04, 0.08)))
        hat = pygame.transform.rotozoom(santa_hat(R * 0.95), 28, 1.0)
        b.blit(hat, hat.get_rect(center=(int(cx - R * 0.62), int(cy - R * 0.95))))
        # panele
        panel(b, sp, 11)
        text(b, "SPEED", "condi", sp.h * 0.20, (240, 240, 240), (sp.centerx, sp.y + sp.h * 0.22))
        panel(b, tp, 12)
        pygame.draw.line(b, XRED, (split, tp.y + tp.h * 0.08), (split, tp.bottom - tp.h * 0.08), 3)
        rows = (("LAP TIME", icon_flag), ("BEST LAP", icon_watch), ("LAST LAP", icon_loop))
        rh = tp.h * 0.86 / 3
        for i, (lbl, icon) in enumerate(rows):
            y = tp.y + tp.h * 0.12 + i * rh
            icon(b, tp.x + tp.w * 0.04, y + rh * 0.28, rh * 0.42)
            text(b, lbl, "condi", rh * 0.24, (230, 230, 230), (tp.x + tp.w * 0.15, y + rh * 0.12), "topleft")
            if i:
                pygame.draw.line(b, (60, 60, 70), (tp.x + tp.w * 0.03, y), (split - 8, y), 1)
        text(b, "DELTA", "condi", rh * 0.30, (240, 240, 240), ((split + tp.right) // 2, tp.y + tp.h * 0.30))
        for i, (r, lbl) in enumerate(zip(strips, ("LAP", "TOP SPEED", "SESJA", "GAZ / POZ."))):
            panel(b, r, 20 + i)
            text(b, lbl, "condi", r.h * 0.22, (230, 230, 230), (r.centerx, r.y + r.h * 0.26))

    s.blit(cached_bg(("santa", round(d.rpm_max), round(d.rpm_step), round(d.redline)), (w, h), bg), (0, 0))

    # sanie lecą tym szybciej, im szybciej płyniesz
    sl = st["sleigh"]
    st["sx"] += dt * w * (0.04 + 0.45 * d.speed_frac)
    if st["sx"] > w + 10:
        st["sx"] = -sl.get_width()
    sy = h * 0.095 + math.sin(now * 2.2) * h * 0.012
    tr = st["trail"]
    if dt > 0:
        tr.append([st["sx"] + sl.get_width() * 0.05, sy + sl.get_height() * 0.75, 1.0])
    for p in tr:
        p[2] -= dt * 0.9
        p[1] += dt * h * 0.02
    st["trail"] = tr = [p for p in tr if p[2] > 0][-90:]
    for x, y, life in tr:
        pygame.draw.circle(s, lerp((40, 30, 70), GOLD, life), (int(x - (1 - life) * w * 0.06), int(y)), max(1, int(3 * life * h / 480)))
    s.blit(sl, (int(st["sx"]), int(sy)))
    st["garland"].draw(s, d, now)

    # wskazówka + odczyt
    frac = clamp(d.rpm / d.rpm_max, 0, 1) if d.rpm_max else 0
    a = math.radians(135 + frac * 270)
    ca, sa = math.cos(a), math.sin(a)
    tip = (cx + ca * R * 0.92, cy + sa * R * 0.92)
    hw = R * 0.035
    pts = [tip, (cx - sa * hw, cy + ca * hw), (cx - ca * R * 0.12, cy - sa * R * 0.12), (cx + sa * hw, cy - ca * hw)]
    pygame.draw.polygon(s, (255, 40, 30), pts)
    pygame.draw.circle(s, (25, 25, 30), (cx, cy), int(R * 0.07))
    pygame.draw.circle(s, (255, 40, 30), (cx, cy), int(R * 0.03))
    hot = d.rpm_frac >= 0.98 and int(now * 8) % 2 == 0
    text(s, fmt_int(d.rpm).replace(" ", ""), "condi", R * 0.36, (255, 60, 50) if hot else (255, 255, 255), (cx, cy + R * 0.14))

    text(s, fmt_int(d.speed), "condi", sp.h * 0.58, (255, 255, 255), (sp.centerx + sp.w * 0.02, sp.y + sp.h * 0.64), "midright")
    text(s, d.unit.lower(), "condi", sp.h * 0.20, (240, 240, 240), (sp.centerx + sp.w * 0.06, sp.y + sp.h * 0.74), "midleft")
    rh = tp.h * 0.86 / 3
    for i, (v, col) in enumerate(((fmt_short(d.cur), (70, 255, 70)), (fmt_short(d.best), (255, 255, 255)),
                                  (fmt_short(d.last), (255, 255, 255)))):
        text(s, v, "condi", rh * 0.45, col, (tp.x + tp.w * 0.15, tp.y + tp.h * 0.12 + i * rh + rh * 0.38), "topleft")
    text(s, fmt_delta(d.delta), "condi", rh * 0.50, delta_color(d.delta, (70, 255, 70)),
         ((split + tp.right) // 2, tp.y + tp.h * 0.58))
    vals = (str(d.lap), f"{int(d.vmax)}", fmt_clock(d.session),
            f"{int(d.throttle * 100)}%" if d.throttle is not None else (f"P{d.position}" if d.position else "--"))
    for r, v in zip(strips, vals):
        text(s, v, "condi", r.h * 0.40, (255, 255, 255), (r.centerx, r.y + r.h * 0.64))

    snow_draw(s, snow_update(st, "snow", w, h, dt, 90, d.speed_frac * 0.8))


# ---------------------------------------------------------------------------
# 2. CHOINKA - bombki zapalają się z obrotami, gwiazda wybucha przy redline
# ---------------------------------------------------------------------------
def draw_tree(s, d, now, dt):
    w, h = s.get_size()
    tx, base, th = int(w * 0.30), int(h * 0.86), int(h * 0.78)
    tiers = [(0.95, 0.32), (0.78, 0.30), (0.60, 0.27), (0.40, 0.24)]   # (szerokość, wysokość) jako ułamek th
    gift_r = pygame.Rect(int(w * 0.60), int(h * 0.50), int(w * 0.36), int(h * 0.37))
    paper = pygame.Rect(int(w * 0.585), int(h * 0.05), int(w * 0.39), int(h * 0.39))
    st = state("tree", (w, h))

    def tier_geom():
        out = []
        y = base - th * 0.10
        for i, (tw, tht) in enumerate(tiers):
            out.append((y, tw * th * 0.62, tht * th))
            y -= tht * th * 0.62
        return out

    geom = tier_geom()
    top_y = geom[-1][0] - geom[-1][2]
    if "baubles" not in st:
        rnd = random.Random(21)
        bl = []
        for (y, half, tht) in geom:
            for row in range(3):
                ry = y - tht * (0.12 + row * 0.27)
                frac = 1 - (y - ry) / tht
                span = half * frac * 0.85
                cnt = 3 + (2 - row)
                for k in range(cnt):
                    x = tx - span + (2 * span) * (k + 0.5) / cnt + rnd.uniform(-4, 4)
                    bl.append((x, ry, rnd.choice(BULBS)))
        bl.sort(key=lambda b_: -b_[1])
        st["baubles"] = bl

    def bg(b, w, h):
        vgradient(b, (0, 0, w, h), (6, 10, 30), (30, 26, 64))
        stars(b, w, h, int(w * h / 2200), 7, 0.7)
        for i in range(6):
            pine(b, w * (0.04 + i * 0.19), h * 0.80, h * 0.18, (14, 40, 28))
        pygame.draw.ellipse(b, SNOW_SH, (-w * 0.2, h * 0.76, w * 1.4, h * 0.6))
        pygame.draw.ellipse(b, SNOW, (-w * 0.2, h * 0.79, w * 1.4, h * 0.6))
        pygame.draw.rect(b, (80, 45, 25), (tx - th * 0.05, base - th * 0.12, th * 0.10, th * 0.12))
        for i, (y, half, tht) in enumerate(geom):
            pygame.draw.polygon(b, (10, 50, 25), [(tx - half - 4, y + 4), (tx + half + 4, y + 4), (tx, y - tht - 4)])
            pygame.draw.polygon(b, (24, 110, 48), [(tx - half, y), (tx + half, y), (tx, y - tht)])
            pygame.draw.polygon(b, (34, 140, 60), [(tx - half * 0.1, y - tht * 0.1), (tx + half * 0.55, y), (tx, y - tht)])
            for k in range(1, 3):    # łańcuch
                ty = y - tht * k * 0.36
                fr = 1 - (y - ty) / tht
                pts = [(tx - half * fr + j * half * fr / 10, ty + math.sin(j * 0.6) * tht * 0.03 + j * tht * 0.008) for j in range(21)]
                pygame.draw.lines(b, (235, 190, 70), False, pts, 2)
        for i, (gx, gw, gh, col, rb) in enumerate(((-0.30, 0.16, 0.12, (200, 30, 40), GOLD), (-0.12, 0.12, 0.09, (40, 120, 220), (240, 240, 240)),
                                                   (0.05, 0.15, 0.13, (40, 170, 80), (230, 40, 50)), (0.22, 0.11, 0.08, (240, 200, 40), (200, 30, 40)))):
            gift(b, (tx + gx * w, base - gh * h + h * 0.02, gw * w * 0.8, gh * h), col, rb)
        # list do Mikołaja
        pygame.draw.rect(b, (60, 40, 25), paper.move(4, 5), border_radius=6)
        pygame.draw.rect(b, (245, 232, 200), paper, border_radius=6)
        for k in range(1, 7):
            y = paper.y + paper.h * k / 7
            pygame.draw.line(b, (210, 190, 160), (paper.x + 10, y), (paper.right - 10, y), 1)
        text(b, "Lista do Mikołaja:", "seri", paper.h * 0.11, (140, 30, 30), (paper.x + 14, paper.y + paper.h * 0.04), "topleft")
        # wielki prezent
        gift(b, gift_r, (190, 20, 35), GOLD)
        pygame.draw.rect(b, (120, 10, 20), (gift_r.x + gift_r.w * 0.10, gift_r.y + gift_r.h * 0.30, gift_r.w * 0.8, gift_r.h * 0.6), border_radius=8)

    s.blit(cached_bg("tree", (w, h), bg), (0, 0))

    bl = st["baubles"]
    f = clamp(d.rpm / d.redline, 0, 1.2) if d.redline else 0
    lit = int(f * len(bl))
    r = max(4, int(h * 0.022))
    for i, (x, y, col) in enumerate(bl):
        if i < lit:
            tw = 0.85 + 0.15 * math.sin(now * 5 + i)
            pygame.draw.circle(s, lerp((24, 110, 48), col, 0.35), (int(x), int(y)), int(r * 1.9))
            c = lerp((0, 0, 0), col, tw)
            pygame.draw.circle(s, c, (int(x), int(y)), r)
            pygame.draw.circle(s, lerp(c, (255, 255, 255), 0.65), (int(x - r * 0.3), int(y - r * 0.3)), max(1, r // 3))
        else:
            pygame.draw.circle(s, lerp((24, 110, 48), col, 0.30), (int(x), int(y)), r)

    sc = (tx, int(top_y - h * 0.01))
    hot = d.rpm_frac >= 0.98
    glow = clamp(d.rpm_frac, 0.15, 1.0)
    if hot:
        rot = now * 3
        for k in range(12):
            a = rot + k * math.pi / 6
            L = h * (0.10 + 0.04 * math.sin(now * 20 + k))
            pygame.draw.line(s, (255, 240, 150), sc, (sc[0] + math.cos(a) * L, sc[1] + math.sin(a) * L), 3)
    sr = h * 0.055 * (1.25 if hot else 1.0)
    star = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = sr if k % 2 == 0 else sr * 0.42
        star.append((sc[0] + math.cos(a) * rr, sc[1] + math.sin(a) * rr))
    pygame.draw.polygon(s, lerp((90, 70, 20), (255, 215, 60), glow), star)
    pygame.draw.polygon(s, (255, 250, 200) if hot else lerp((90, 70, 20), (255, 240, 160), glow), star, 2)

    lines = [f"okrążenie nr {d.lap}", f"teraz:  {fmt_lap(d.cur)}", f"ostatnie: {fmt_lap(d.last)}",
             f"najlepsze: {fmt_lap(d.best)}", f"delta: {fmt_delta(d.delta)}"]
    for i, ln in enumerate(lines):
        col = delta_color(d.delta, (30, 120, 40), (190, 30, 30), (60, 40, 30)) if i == 4 else (60, 40, 30)
        text(s, ln, "seri", paper.h * 0.095, col, (paper.x + paper.w * 0.06, paper.y + paper.h * (0.22 + i * 0.145)), "topleft", bold=False)
    text(s, fmt_int(d.speed), "condi", gift_r.h * 0.36, GOLD, (gift_r.centerx, gift_r.y + gift_r.h * 0.55))
    text(s, d.unit, "condi", gift_r.h * 0.11, (255, 230, 180), (gift_r.centerx, gift_r.y + gift_r.h * 0.80))
    msg = f"WESOŁYCH REDLINE!  {fmt_int(d.rpm)}" if hot else f"{fmt_int(d.rpm)} OBR/MIN"
    col = (230, 20, 30) if (not hot or int(now * 6) % 2 == 0) else (40, 140, 60)
    text(s, msg, "condi", h * 0.05, col, (tx, int(h * 0.955)))
    snow_draw(s, snow_update(st, "snow", w, h, dt, 80, d.speed_frac * 0.7))


# ---------------------------------------------------------------------------
# 3. ŚNIEŻNA KULA - śnieg w środku wiruje z obrotami, przy redline kula się trzęsie
# ---------------------------------------------------------------------------
def draw_globe(s, d, now, dt):
    w, h = s.get_size()
    R = int(min(h * 0.37, w * 0.30))
    cx, cy = int(w * 0.34), int(h * 0.43)
    side = pygame.Rect(int(w * 0.70), int(h * 0.10), int(w * 0.28), int(h * 0.80))
    st = state("globe", (w, h))

    def bg(b, w, h):
        vgradient(b, (0, 0, w, h * 0.78), (40, 18, 20), (70, 34, 26))
        rnd = random.Random(2)
        for _ in range(18):   # rozmyte światełka w tle
            col = rnd.choice(BULBS)
            x, y, r = rnd.uniform(0, w), rnd.uniform(0, h * 0.7), rnd.uniform(h * 0.02, h * 0.06)
            for k in range(4, 0, -1):
                pygame.draw.circle(b, lerp((55, 26, 23), col, 0.12 * (5 - k)), (int(x), int(y)), int(r * k / 2.5))
        vgradient(b, (0, h * 0.78, w, h * 0.22), (90, 55, 30), (50, 28, 14))
        pygame.draw.line(b, (120, 75, 40), (0, h * 0.78), (w, h * 0.78), 3)
        # podstawa
        base = [(cx - R * 0.78, cy + R * 0.80), (cx + R * 0.78, cy + R * 0.80), (cx + R * 1.0, cy + R * 1.22), (cx - R * 1.0, cy + R * 1.22)]
        pygame.draw.polygon(b, (70, 35, 18), base)
        pygame.draw.polygon(b, (180, 140, 60), base, 3)
        pygame.draw.rect(b, (200, 160, 70), (cx - R * 0.55, cy + R * 0.92, R * 1.1, R * 0.24), border_radius=6)
        pygame.draw.rect(b, (120, 90, 40), (cx - R * 0.55, cy + R * 0.92, R * 1.1, R * 0.24), 2, border_radius=6)
        # wnętrze kuli
        inner = pygame.Surface((2 * R, 2 * R), pygame.SRCALPHA)
        vgradient(inner, (0, 0, 2 * R, 2 * R), (20, 40, 90), (60, 120, 160))
        pygame.draw.ellipse(inner, SNOW, (-R * 0.2, R * 1.35, R * 2.4, R * 1.2))
        pine(inner, R * 0.45, R * 1.55, R * 0.55, (20, 80, 40))
        pine(inner, R * 1.55, R * 1.60, R * 0.45, (20, 80, 40))
        hx, hy = R * 0.80, R * 1.30
        pygame.draw.rect(inner, (150, 60, 40), (hx, hy, R * 0.42, R * 0.28))
        pygame.draw.polygon(inner, SNOW, [(hx - R * 0.06, hy + 2), (hx + R * 0.48, hy + 2), (hx + R * 0.21, hy - R * 0.22)])
        pygame.draw.rect(inner, (255, 210, 90), (hx + R * 0.08, hy + R * 0.08, R * 0.1, R * 0.1))
        pygame.draw.rect(inner, (255, 210, 90), (hx + R * 0.25, hy + R * 0.08, R * 0.1, R * 0.1))
        mask = pygame.Surface((2 * R, 2 * R), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (R, R), R)
        inner.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        b.blit(inner, (cx - R, cy - R))
        pygame.draw.circle(b, (200, 225, 255), (cx, cy), R, 3)
        panel(b, side, 31, accent=(200, 30, 40))
        for i, lbl in enumerate(("RPM", "OKRĄŻENIE", "OSTATNIE", "NAJLEPSZE", "DELTA")):
            text(b, lbl, "condi", side.h * 0.045, (220, 200, 200), (side.x + side.w * 0.10, side.y + side.h * (0.06 + i * 0.19)), "topleft")

    s.blit(cached_bg("globe", (w, h), bg), (0, 0))
    if "hl" not in st:
        hl = pygame.Surface((2 * R, 2 * R), pygame.SRCALPHA)
        pygame.draw.ellipse(hl, (255, 255, 255, 55), (R * 0.25, R * 0.15, R * 0.7, R * 0.45))
        pygame.draw.ellipse(hl, (255, 255, 255, 90), (R * 0.38, R * 0.22, R * 0.25, R * 0.14))
        pygame.draw.arc(hl, (255, 255, 255, 70), (R * 0.1, R * 0.1, R * 1.8, R * 1.8), 2.2, 2.9, 4)
        st["hl"] = finalize(hl)
        rnd = random.Random(4)
        st["p"] = [[rnd.uniform(0, 6.28), rnd.uniform(0.1, 0.92), rnd.uniform(0.7, 1.3), rnd.uniform(1.0, 2.6)] for _ in range(130)]

    f = clamp(d.rpm_frac, 0, 1.2)
    hot = f >= 0.98
    shake = (random.uniform(-1, 1) * R * 0.03, random.uniform(-1, 1) * R * 0.03) if hot else (0, 0)
    swirl = 0.15 + 3.5 * f
    for p in st["p"]:
        p[0] += dt * swirl * p[2] * (1.2 - p[1])
        p[1] += dt * (0.03 * p[2] - 0.20 * f * math.sin(p[0] * 2 + now))
        if p[1] > 0.93:
            p[1] = random.uniform(0.05, 0.4)
        if p[1] < 0.05:
            p[1] = 0.05
        x = cx + shake[0] + math.cos(p[0]) * p[1] * R
        y = cy + shake[1] + math.sin(p[0]) * p[1] * R * 0.95 + (1 - f) * p[1] * R * 0.1
        pygame.draw.circle(s, SNOW, (int(x), int(y)), max(1, int(p[3] * h / 480)))

    text(s, fmt_int(d.speed), "condi", R * 0.50, (255, 255, 255), (cx + shake[0], cy - R * 0.32 + shake[1]))
    text(s, d.unit, "condi", R * 0.13, (220, 235, 255), (cx + shake[0], cy - R * 0.02 + shake[1]))
    s.blit(st["hl"], (cx - R, cy - R))
    fr = clamp(d.rpm / d.rpm_max, 0, 1) if d.rpm_max else 0
    arc_poly(s, (60, 30, 30), (cx, cy), R * 1.04, R * 1.10, 0, 1, 135, 270)
    arc_poly(s, rpm_heat(clamp(f, 0, 1)), (cx, cy), R * 1.04, R * 1.10, 0, fr, 135, 270)
    text(s, f"LAP {d.lap}   {fmt_short(d.cur)}", "condi", R * 0.12, (60, 35, 10), (cx, cy + R * 1.04))
    if hot:
        text(s, "TRZĘSIE!", "condi", h * 0.06, (255, 220, 120), (cx, int(h * 0.95)))

    vals = [(fmt_int(d.rpm), (255, 80, 70) if hot else (255, 255, 255)), (str(d.lap), (255, 255, 255)),
            (fmt_short(d.last), (255, 255, 255)), (fmt_short(d.best), (255, 220, 120)),
            (fmt_delta(d.delta), delta_color(d.delta, (70, 255, 90)))]
    for i, (v, col) in enumerate(vals):
        text(s, v, "condi", side.h * 0.085, col, (side.right - side.w * 0.08, side.y + side.h * (0.105 + i * 0.19)), "topright")
    snow_draw(s, snow_update(st, "snow", w, h, dt, 40, 0.0), (255, 255, 255))


# ---------------------------------------------------------------------------
# 4. SANIE - przelot nad wioską pod zorzą polarną, krajobraz pędzi z prędkością
# ---------------------------------------------------------------------------
def _layer(w, h, kind, seed):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    rnd = random.Random(seed)
    if kind == "mount":
        pts = [(0, h)]
        x = 0
        while x <= w:
            pts.append((x, h * rnd.uniform(0.55, 0.75)))
            x += w / 7
        pts[-1] = (w, pts[1][1])
        pts.append((w, h))
        pygame.draw.polygon(s, (78, 88, 150), pts)
        for i in range(1, len(pts) - 2):
            px, py = pts[i]
            if py < h * 0.66:
                pygame.draw.polygon(s, (220, 230, 250), [(px, py), (px - w * 0.025, py + h * 0.06), (px + w * 0.025, py + h * 0.06)])
    elif kind == "forest":
        for i in range(14):
            pine(s, (i + 0.5) * w / 14 + rnd.uniform(-8, 8), h * 0.98, h * rnd.uniform(0.45, 0.75), (16, 50, 36))
    else:   # wioska
        x = 10
        while x < w - 40:
            hw_, hh = rnd.uniform(0.06, 0.10) * w, rnd.uniform(0.30, 0.45) * h
            col = rnd.choice([(120, 50, 40), (90, 60, 45), (70, 50, 80), (130, 90, 50)])
            pygame.draw.rect(s, col, (x, h - hh, hw_, hh))
            pygame.draw.polygon(s, SNOW, [(x - 6, h - hh + 2), (x + hw_ + 6, h - hh + 2), (x + hw_ / 2, h - hh - hh * 0.5)])
            pygame.draw.rect(s, (70, 40, 30), (x + hw_ * 0.7, h - hh - hh * 0.35, hw_ * 0.12, hh * 0.3))
            for k in range(2):
                pygame.draw.rect(s, (255, 205, 90), (x + hw_ * (0.15 + k * 0.45), h - hh * 0.65, hw_ * 0.22, hh * 0.22))
            x += hw_ + rnd.uniform(0.03, 0.08) * w
        pygame.draw.rect(s, SNOW, (0, h - h * 0.08, w, h * 0.08))
    return finalize(s)


def draw_sleigh(s, d, now, dt):
    w, h = s.get_size()
    st = state("sleighride", (w, h))
    if "layers" not in st:
        st["layers"] = [(_layer(w, int(h * 0.45), "mount", 1), 0.08, int(h * 0.38)),
                        (_layer(w, int(h * 0.30), "forest", 2), 0.30, int(h * 0.50)),
                        (_layer(w, int(h * 0.30), "village", 3), 0.75, int(h * 0.58))]
        st["off"] = [0.0, 0.0, 0.0]
        st["sleigh"] = sleigh_sprite(int(h * 0.12))
        st["trail"] = []
        # ramka w cukierkowe paski (rysowana na wierzchu krajobrazu)
        bx = pygame.Rect(int(w * 0.10), int(h * 0.855), int(w * 0.80), int(h * 0.125))
        box = pygame.Surface(bx.size)
        box.fill((245, 245, 245))
        k = -bx.h
        while k < bx.w:
            pygame.draw.polygon(box, (210, 25, 35), [(k, bx.h), (k + 12, bx.h), (k + 12 + bx.h, 0), (k + bx.h, 0)])
            k += 24
        pygame.draw.rect(box, (14, 10, 24), pygame.Rect(0, 0, bx.w, bx.h).inflate(-12, -12), border_radius=6)
        st["box"] = finalize(box, alpha=False)

    def bg(b, w, h):
        vgradient(b, (0, 0, w, h), (4, 6, 22), (40, 26, 70))
        stars(b, w, h, int(w * h / 1500), 12, 0.8)
        moon(b, (int(w * 0.80), int(h * 0.20)), int(h * 0.07))

    s.blit(cached_bg("sleighride", (w, h), bg), (0, 0))

    # zorza polarna
    for band, (col, base_y, amp, spd) in enumerate((((40, 255, 140), 0.18, 0.06, 0.6), ((60, 200, 255), 0.26, 0.05, 0.9), ((180, 80, 255), 0.12, 0.04, 0.4))):
        for i in range(0, w, 6):
            y0 = h * (base_y + amp * math.sin(i / w * 7 + now * spd + band))
            L = h * (0.08 + 0.05 * math.sin(i / w * 13 - now * spd * 1.3))
            pygame.draw.line(s, lerp((10, 10, 40), col, 0.22 + 0.12 * math.sin(i * 0.05 + now)), (i, y0), (i, y0 + L), 5)

    v = w * (0.04 + 0.9 * d.speed_frac)
    for i, (lay, k, y) in enumerate(st["layers"]):
        st["off"][i] = (st["off"][i] + dt * v * k) % w
        x = -int(st["off"][i])
        s.blit(lay, (x, y))
        s.blit(lay, (x + w, y))

    f = clamp(d.rpm_frac, 0, 1.2)
    hot = f >= 0.98
    sl = st["sleigh"]
    bob = math.sin(now * (2 + 8 * min(1, f))) * h * 0.02
    sx, sy = int(w * 0.12), int(h * 0.36 + bob)
    tr = st["trail"]
    if dt > 0:
        for _ in range(2):
            tr.append([sx + sl.get_width() * 0.03, sy + sl.get_height() * 0.6 + random.uniform(-6, 6), 1.0, random.random()])
    for p in tr:
        p[2] -= dt * 1.2
        p[0] -= dt * v * 0.9 + dt * w * 0.05
    st["trail"] = tr = [p for p in tr if p[2] > 0][-140:]
    for x, y, life, hue in tr:
        if hot:
            r, g, b_ = colorsys.hsv_to_rgb((hue + now) % 1, 1, 1)
            col = (int(r * 255), int(g * 255), int(b_ * 255))
        else:
            col = rpm_heat(clamp(f, 0, 1))
        pygame.draw.circle(s, lerp((20, 15, 40), col, life), (int(x), int(y)), max(1, int(4 * life * h / 480)))
    s.blit(sl, (sx, sy))

    glow_text(s, fmt_int(d.rpm), "condi", h * 0.12, (255, 255, 255), (255, 40, 60) if hot else (40, 120, 60), (w * 0.03, h * 0.03), "topleft")
    text(s, "RPM", "condi", h * 0.04, (200, 255, 210), (w * 0.035, h * 0.17), "topleft")
    glow_text(s, fmt_int(d.speed), "condi", h * 0.12, (255, 255, 255), (40, 90, 160), (w * 0.97, h * 0.03), "topright")
    text(s, d.unit, "condi", h * 0.04, (190, 220, 255), (w * 0.965, h * 0.17), "topright")
    bx = pygame.Rect(int(w * 0.10), int(h * 0.855), int(w * 0.80), int(h * 0.125))
    s.blit(st["box"], bx.topleft)
    items = [("LAP", str(d.lap)), ("TERAZ", fmt_short(d.cur)), ("BEST", fmt_short(d.best)), ("DELTA", fmt_delta(d.delta))]
    for i, (lbl, val) in enumerate(items):
        x = bx.x + bx.w * (i + 0.5) / 4
        text(s, lbl, "condi", bx.h * 0.24, (255, 150, 150), (x, bx.y + bx.h * 0.32))
        text(s, val, "condi", bx.h * 0.36, delta_color(d.delta, (90, 255, 110)) if lbl == "DELTA" else (255, 255, 255), (x, bx.y + bx.h * 0.66))
    if hot and int(now * 6) % 2 == 0:
        glow_text(s, "TURBO RENIFERY!", "condi", h * 0.08, GOLD, (200, 30, 40), (w // 2, int(h * 0.27)))


# ---------------------------------------------------------------------------
# 5. SWETER - brzydki świąteczny sweter, liczby wydziergane oczkami
# ---------------------------------------------------------------------------
FONT5x7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    " ": ["00000"] * 7,
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
}
REINDEER = ["....##...##..", ".....#...#...", "......###....", ".....#####...", "....##.#.....",
            "#..#######...", ".#########...", ".#.#...#.#...", ".#.#...#.#..."]
FLAKE = ["..#.#..", "#..#..#", ".#.#.#.", "..###..", ".#.#.#.", "#..#..#", "..#.#.."]


def _stitch(c, col):
    s = pygame.Surface((c, c))
    s.fill(lerp(col, (0, 0, 0), 0.55))
    dark = lerp(col, (0, 0, 0), 0.25)
    pygame.draw.polygon(s, dark, [(0, 0), (c * 0.5, c * 0.35), (c * 0.5, c), (0, c * 0.6)])
    pygame.draw.polygon(s, dark, [(c, 0), (c * 0.5, c * 0.35), (c * 0.5, c), (c, c * 0.6)])
    pygame.draw.polygon(s, col, [(c * 0.08, c * 0.05), (c * 0.46, c * 0.38), (c * 0.46, c * 0.88), (c * 0.08, c * 0.55)])
    pygame.draw.polygon(s, col, [(c * 0.92, c * 0.05), (c * 0.54, c * 0.38), (c * 0.54, c * 0.88), (c * 0.92, c * 0.55)])
    pygame.draw.line(s, lerp(col, (255, 255, 255), 0.25), (c * 0.15, c * 0.15), (c * 0.40, c * 0.38), 1)
    return finalize(s, alpha=False)


def draw_sweater(s, d, now, dt):
    w, h = s.get_size()
    rows = 44
    c = max(5, h // rows)
    cols = w // c
    ox, oy = (w - cols * c) // 2, (h - rows * c) // 2
    st = state("sweater", (w, h))
    if "sp" not in st:
        st["sp"] = {name: _stitch(c, col) for name, col in (
            ("red", (190, 25, 35)), ("red2", (170, 20, 30)), ("white", (245, 245, 240)), ("green", (30, 140, 60)),
            ("gold", (250, 200, 60)), ("dim", (120, 20, 28)), ("lime", (120, 230, 80)), ("hot", (255, 120, 40)))}
    sp = st["sp"]

    def cell(surf, col_name, cx_, cy_):
        surf.blit(sp[col_name], (ox + cx_ * c, oy + cy_ * c))

    def bg(b, w, h):
        b.fill((60, 8, 12))
        rnd = random.Random(1)
        grid = [["red" if rnd.random() < 0.8 else "red2" for _ in range(cols)] for _ in range(rows)]
        for band_y in (0, rows - 3):     # zygzaki
            for x in range(cols):
                grid[band_y][x] = "green"
                grid[band_y + 2][x] = "green"
                grid[band_y + 1][x] = "white" if x % 4 in (0, 1) else "green"
        x = 2                              # renifery i śnieżynki u góry
        k = 0
        while x + 13 < cols:
            if k % 2 == 0:
                for ry, row in enumerate(REINDEER):
                    for rx, ch in enumerate(row):
                        if ch == "#":
                            grid[3 + ry][x + rx] = "white"
                x += 15
            else:
                for ry, row in enumerate(FLAKE):
                    for rx, ch in enumerate(row):
                        if ch == "#":
                            grid[4 + ry][x + rx] = "white"
                x += 10
            k += 1
        for y in (12, rows - 5):
            for x in range(cols):
                if x % 3 == 1:
                    grid[y][x] = "white"
        for y in range(rows):
            for x in range(cols):
                b.blit(sp[grid[y][x]], (ox + x * c, oy + y * c))

    s.blit(cached_bg("sweater", (w, h), bg), (0, 0))

    def knit(txt, row, col_name, center=True):
        txt = txt.upper()
        width = len(txt) * 6 - 1
        x0 = (cols - width) // 2 if center else 2
        for i, ch in enumerate(txt):
            g = FONT5x7.get(ch, FONT5x7[" "])
            for ry in range(7):
                for rx in range(5):
                    if g[ry][rx] == "1":
                        cell(s, col_name, x0 + i * 6 + rx, row + ry)

    f = clamp(d.rpm_frac, 0, 1.2)
    hot = f >= 0.98
    flash = "gold" if hot and int(now * 6) % 2 == 0 else "white"
    knit(fmt_int(d.rpm).replace(" ", "") + " RPM", 14, flash)
    lit = int(clamp(d.rpm / d.rpm_max, 0, 1) * (cols - 4)) if d.rpm_max else 0
    red_at = int(clamp(d.redline / d.rpm_max, 0, 1) * (cols - 4)) if d.rpm_max else cols
    for x in range(cols - 4):
        name = ("hot" if x >= red_at else "lime") if x < lit else "dim"
        cell(s, name, 2 + x, 22)
    unit = d.unit.upper().replace("KM/H", "KMH")
    knit(f"{int(d.speed)} {unit}", 24, "white")
    knit(fmt_short(d.cur).replace(" ", ""), 32, "gold" if d.delta is not None and d.delta <= 0 else "white")


XMAS = [
    dict(name="xmas_santa", label="MIKOŁAJ", draw=draw_santa),
    dict(name="xmas_tree", label="CHOINKA", draw=draw_tree),
    dict(name="xmas_globe", label="ŚNIEŻNA KULA", draw=draw_globe),
    dict(name="xmas_sleigh", label="SANIE", draw=draw_sleigh),
    dict(name="xmas_sweater", label="SWETER", draw=draw_sweater),
]
XMAS_BY_NAME = {x["name"]: x for x in XMAS}
