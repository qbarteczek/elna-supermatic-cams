# -*- coding: utf-8 -*-
"""Wspólne narzędzia rysunku (ramka, linie, wymiary, pola formularza).

Skopiowane z krzywki-do-husqvarna/tools/rysunek/rysunek_pomiarowy.py (ten sam styl arkuszy).
"""
import math
import os
import sys

from reportlab.lib.colors import Color, black, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


def find_font(names):
    dirs = [r"C:\Windows\Fonts", "/usr/share/fonts/TTF", "/usr/share/fonts/truetype/dejavu",
            "/usr/share/fonts/dejavu", os.path.expanduser("~/.local/share/fonts")]
    for d in dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    sys.exit("Brak czcionki DejaVu (" + ", ".join(names) + ")")


pdfmetrics.registerFont(TTFont("ISO", find_font(["DejaVuSansCondensed-Oblique.ttf"])))
pdfmetrics.registerFont(TTFont("ISOB", find_font(["DejaVuSansCondensed-BoldOblique.ttf"])))
pdfmetrics.registerFont(TTFont("ISOR", find_font(["DejaVuSansCondensed.ttf"])))

GRAY = Color(0.45, 0.45, 0.45)
FIELD_BG = Color(1, 1, 0.82)
PAGE_W, PAGE_H = 420, 297
N_SHEETS = 3


def fmt(v, nd=2):
    return f"{v:.{nd}f}".replace(".", ",")


class Sheet:
    def __init__(self, c):
        self.c = c
        self.names = set()

    # --- podstawowe
    def style(self, k):
        c = self.c
        c.setStrokeColor(black)
        c.setDash()
        if k == "thick":
            c.setLineWidth(0.5 * mm)
        elif k == "thin":
            c.setLineWidth(0.25 * mm)
        elif k == "axis":
            c.setLineWidth(0.25 * mm)
            c.setDash([8 * mm, 1.5 * mm, 1 * mm, 1.5 * mm])
        elif k == "hidden":
            c.setLineWidth(0.35 * mm)
            c.setDash([2.5 * mm, 1.2 * mm])
        elif k == "cut":
            c.setLineWidth(0.7 * mm)
        c.setLineCap(0)
        c.setLineJoin(1)

    def line(self, x1, y1, x2, y2, k="thick"):
        self.style(k)
        self.c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm)

    def poly(self, pts, k="thick", close=False):
        self.style(k)
        p = self.c.beginPath()
        p.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for x, y in pts[1:]:
            p.lineTo(x * mm, y * mm)
        if close:
            p.close()
        self.c.drawPath(p, stroke=1, fill=0)

    def circle(self, cx, cy, r, k="thick"):
        self.style(k)
        self.c.circle(cx * mm, cy * mm, r * mm, stroke=1, fill=0)

    def arc(self, cx, cy, r, a0, a1, k="thick"):
        self.style(k)
        self.c.arc((cx - r) * mm, (cy - r) * mm, (cx + r) * mm, (cy + r) * mm, a0, a1 - a0)

    def text(self, x, y, s, size=3.5, anchor="l", font="ISO", color=black, rot=0):
        c = self.c
        c.saveState()
        c.setFillColor(color)
        c.setFont(font, size * mm / 0.72 * 0.72)  # wysokość pisma ~ size mm
        c.translate(x * mm, y * mm)
        if rot:
            c.rotate(rot)
        if anchor == "c":
            c.drawCentredString(0, 0, s)
        elif anchor == "r":
            c.drawRightString(0, 0, s)
        else:
            c.drawString(0, 0, s)
        c.restoreState()

    def arrow(self, tx, ty, dx, dy, L=3.0, w=0.8):
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        bx, by = tx - dx * L, ty - dy * L
        c = self.c
        c.saveState()
        c.setFillColor(black)
        c.setLineWidth(0.1 * mm)
        p = c.beginPath()
        p.moveTo(tx * mm, ty * mm)
        p.lineTo((bx - dy * w) * mm, (by + dx * w) * mm)
        p.lineTo((bx + dy * w) * mm, (by - dx * w) * mm)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
        c.restoreState()

    def hatch(self, pts, spacing=1.5, ang=45):
        c = self.c
        c.saveState()
        p = c.beginPath()
        p.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for x, y in pts[1:]:
            p.lineTo(x * mm, y * mm)
        p.close()
        c.clipPath(p, stroke=0, fill=0)
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        self.style("thin")
        c.setLineWidth(0.18 * mm)
        t = math.tan(math.radians(ang))
        span = (x1 - x0) + (y1 - y0) / t
        k = -((y1 - y0) / t)
        while k < span + (x1 - x0):
            xa = x0 + k
            c.line(xa * mm, y0 * mm, (xa + (y1 - y0) / t) * mm, y1 * mm)
            k += spacing / math.sin(math.radians(ang))
        c.restoreState()

    def wavy(self, x1, y1, x2, y2, amp=0.8, waves=2):
        """Cienka linia urwania (odręczna) między dwoma punktami."""
        n = 40
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        pts = []
        for i in range(n + 1):
            t = i / n
            off = amp * math.sin(2 * math.pi * waves * t)
            pts.append((x1 + dx * t + nx * off, y1 + dy * t + ny * off))
        self.poly(pts, "thin")

    def mask(self, x, y, w, h):
        c = self.c
        c.saveState()
        c.setFillColor(white)
        c.rect(x * mm, y * mm, w * mm, h * mm, stroke=0, fill=1)
        c.restoreState()

    # --- pole do wpisania
    def field(self, code, x, y, cad, unit="", anchor="c", fw=16, cad_pos="r", prefix="", nd=2,
              tip=""):
        """[kod][pole] CAD ...  ; (x,y) = punkt zakotwiczenia dolnej krawędzi pola."""
        label = (prefix + " " + code).strip() if prefix else code
        lw = max(7.0, len(label) * 2.05 + 1.5)
        tw = lw + fw
        xl = {"c": x - tw / 2, "l": x, "r": x - tw}[anchor]
        h = 5.5
        self.mask(xl, y - 0.3, lw, h + 0.6)
        self.text(xl + lw - 0.8, y + 1.5, label, 2.8, "r", "ISOB")
        name = code.replace(" ", "_")
        assert name not in self.names, name
        self.names.add(name)
        self.c.acroForm.textfield(
            name=name, tooltip=(tip or code) + (f" (CAD {cad})" if cad != "" else ""),
            x=(xl + lw) * mm, y=y * mm, width=fw * mm, height=h * mm,
            borderWidth=0.6, borderColor=black, fillColor=FIELD_BG, textColor=black,
            fontName="Helvetica", fontSize=9, forceBorder=True)
        if cad != "":
            s = cad if isinstance(cad, str) else fmt(cad, nd)
            s = "CAD " + s + unit
            if cad_pos == "r":
                self.text(xl + tw + 1, y + 1.7, s, 2.2, "l", "ISOR", GRAY)
            else:
                self.text(xl + lw + fw / 2, y - 2.6, s, 2.2, "c", "ISOR", GRAY)
        return xl, tw

    # --- wymiary
    def dim_h(self, x1, x2, yd, r1, r2, code, cad, prefix="", fx=None, fy=None, fanchor="c",
              cad_pos="r", nd=2):
        for x, ry in ((x1, r1), (x2, r2)):
            if ry is None:
                continue
            s = 1 if yd > ry else -1
            self.line(x, ry + s * 1.0, x, yd + s * 2.0, "thin")
        L = abs(x2 - x1)
        a, b = min(x1, x2), max(x1, x2)
        if L >= 9:
            self.line(a, yd, b, yd, "thin")
            self.arrow(a, yd, -1, 0)
            self.arrow(b, yd, 1, 0)
        else:
            self.line(a - 7, yd, b + 7, yd, "thin")
            self.arrow(a, yd, 1, 0)
            self.arrow(b, yd, -1, 0)
        fx = (a + b) / 2 if fx is None else fx
        fy = yd + 1.0 if fy is None else fy
        self.field(code, fx, fy, cad, anchor=fanchor, cad_pos=cad_pos, prefix=prefix, nd=nd)

    def dim_v(self, y1, y2, xd, r1, r2, code, cad, prefix="", side="r", fy=None, cad_pos="r", nd=2,
              fx=None):
        for y, rx in ((y1, r1), (y2, r2)):
            if rx is None:
                continue
            s = 1 if xd > rx else -1
            self.line(rx + s * 1.0, y, xd + s * 2.0, y, "thin")
        L = abs(y2 - y1)
        a, b = min(y1, y2), max(y1, y2)
        if L >= 9:
            self.line(xd, a, xd, b, "thin")
            self.arrow(xd, a, 0, -1)
            self.arrow(xd, b, 0, 1)
        else:
            self.line(xd, a - 7, xd, b + 7, "thin")
            self.arrow(xd, a, 0, 1)
            self.arrow(xd, b, 0, -1)
        fy = (a + b) / 2 - 2.75 if fy is None else fy
        if fx is None:
            fx = xd + 1.5 if side == "r" else xd - 1.5
        self.field(code, fx, fy, cad, anchor="l" if side == "r" else "r", cad_pos=cad_pos,
                   prefix=prefix, nd=nd)

    def dim_diam(self, cx, cy, r, ang, code, cad, reach, shoulder_dir=None, cad_pos="b", nd=2):
        """Wymiar średnicy: linia przez środek, strzałki na okręgu, półka z polem."""
        u = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
        p1 = (cx - r * u[0], cy - r * u[1])
        p2 = (cx + r * u[0], cy + r * u[1])
        pe = (cx + reach * u[0], cy + reach * u[1])
        self.line(p1[0], p1[1], pe[0], pe[1], "thin")
        self.arrow(p1[0], p1[1], -u[0], -u[1])
        self.arrow(p2[0], p2[1], u[0], u[1])
        sd = shoulder_dir if shoulder_dir is not None else (1 if u[0] >= 0 else -1)
        lab = "Ø " + code
        lw = max(7.0, len(lab) * 2.05 + 1.5)
        tw = lw + 16
        self.line(pe[0], pe[1], pe[0] + sd * (tw + 1), pe[1], "thin")
        fx = pe[0] + sd * 0.5
        self.field(code, fx, pe[1] + 0.8, cad, anchor="l" if sd > 0 else "r", cad_pos=cad_pos,
                   prefix="Ø", nd=nd)

    def leader(self, tx, ty, kx, ky, code, cad, sd=1, prefix="", unit="", cad_pos="b", dot=False,
               nd=2, tip=""):
        self.line(tx, ty, kx, ky, "thin")
        if dot:
            self.c.setFillColor(black)
            self.c.circle(tx * mm, ty * mm, 0.6 * mm, stroke=0, fill=1)
        else:
            self.arrow(tx, ty, tx - kx, ty - ky)
        lab = (prefix + " " + code).strip()
        lw = max(7.0, len(lab) * 2.05 + 1.5)
        tw = lw + 16
        self.line(kx, ky, kx + sd * (tw + 1), ky, "thin")
        self.field(code, kx + sd * 0.5, ky + 0.8, cad, anchor="l" if sd > 0 else "r",
                   cad_pos=cad_pos, prefix=prefix, unit=unit, nd=nd, tip=tip)

