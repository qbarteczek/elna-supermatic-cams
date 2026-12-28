# -*- coding: utf-8 -*-
"""Rysunek pomiarowy krzywki Elna Supermatic z polami formularza na wymiary z suwmiarki.

Trzy arkusze A3 (metoda rzutowania E):
  1. przekrój A-A przez szczelinę + widok od dołu + tabela cech dodatkowych,
  2. profil roboczy: widok z góry z 18 pozycjami co 20° i tabelą grubości ścianki a0..a17
     oraz średnic M0..M8 (pozycje i oraz i+9),
  3. nakładka 1:1 do przyłożenia krzywki + instrukcja skanu / zdjęcia z podziałką.

Przy każdym polu jest szara wartość z obecnego modelu
(models/measured_parametric_single_v1/_elna_measured_common.scad i profiles/cam_NN_profile.json).

Uruchomienie:  python tools/rysunek/rysunek_pomiarowy.py [--krzywka 03]
Wynik:         docs/pomiary/rysunek_pomiarowy_ELNA_kNN.pdf
Wymaga:        reportlab
"""
import argparse
import json
import math
import os

from reportlab.lib.colors import black
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

import rysunek_base as rb
from rysunek_base import GRAY, FIELD_BG, PAGE_W, PAGE_H, fmt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
MODEL = os.path.join(ROOT, "models", "measured_parametric_single_v1")

# ---------------------------------------------------------------- model (mm) = _elna_measured_common.scad
OVERALL_R = 21.82
BODY_R = 18.55
THROW = OVERALL_R - BODY_R
TOTAL_H = 7.308
TOP_H = 6.999
LABEL_H = 0.309
LOBE_H = 4.499
RING_H = 1.2
HOLE_R = 8.25
CB_R, CB_H, CONE_H = 9.5, 1.5, 1.5
SLOT_W, SLOT_LEN, SLOT_DEPTH, SLOT_GAP = 3.0, 4.1, 5.5, 1.0
SLOT_R0 = CB_R + SLOT_GAP            # 10.5
SLOT_R1 = SLOT_R0 + SLOT_LEN         # 14.6
NOTCH_W, NOTCH_LEN, NOTCH_D = 0.8, 1.0, 0.5
N_SHEETS = 3
rb.N_SHEETS = N_SHEETS
DATE = "2026-12-28"


def load_cam(nr):
    with open(os.path.join(MODEL, "profiles", f"cam_{nr}_profile.json"), encoding="utf-8") as f:
        d = json.load(f)
    return d["profile_values_nominal_0_3"], d.get("surface_mode", "smooth"), d.get("name", "")


def radius(v):
    return BODY_R + max(0.0, min(3.0, v)) / 3.0 * THROW


def profile_polar(values, mode):
    """(kąt w stopniach zgodnie z ruchem wskazówek od szczeliny, R) - jak elna_profile_points()."""
    pts = []
    if mode == "stepped":
        for i in range(18):
            r = radius(values[i])
            for k in range(8):
                pts.append((i * 20 - 7 + 2 * k, r))
    else:
        for deg in range(0, 360, 2):
            fi = deg / 20
            i0 = int(math.floor(fi)) % 18
            i1 = (i0 + 1) % 18
            t = fi - math.floor(fi)
            ts = (1 - math.cos(t * math.pi)) / 2
            v = max(0, min(3, values[i0])) * (1 - ts) + max(0, min(3, values[i1])) * ts
            pts.append((deg, BODY_R + v / 3 * THROW))
    return pts


def xy(cx, cy, s, ang, r, mirror=False):
    a = math.radians(ang)
    x = r * math.sin(a)
    return (cx + (-x if mirror else x) * s, cy + r * math.cos(a) * s)


class Sheet(rb.Sheet):
    def frame(self, sheet_no, scale, title2, nr):
        c = self.c
        self.style("thick")
        c.setLineWidth(0.7 * mm)
        c.rect(20 * mm, 10 * mm, 390 * mm, 277 * mm)
        for x, y, x2, y2 in ((210, 287, 210, 292), (210, 10, 210, 5), (20, 148.5, 15, 148.5),
                             (410, 148.5, 415, 148.5)):
            self.line(x, y, x2, y2, "thick")
        X, Y, W, H = 230, 10, 180, 42
        c.setLineWidth(0.5 * mm)
        c.rect(X * mm, Y * mm, W * mm, H * mm)
        for yy in (Y + 10, Y + 18, Y + 26, Y + 34):
            self.line(X, yy, X + W, yy, "thin")
        for xx in (X + 40, X + 110, X + 140):
            self.line(xx, Y, xx, Y + 26, "thin")
        self.line(X + 140, Y + 26, X + 140, Y + 42, "thin")

        def cell(x, y, lab, val, size=3.0, font="ISO"):
            self.text(x + 1, y + 5.6, lab, 1.8, "l", "ISOR", GRAY)
            self.text(x + 1.5, y + 1.6, val, size, "l", font)

        self.text(X + 2, Y + 36.5, "KRZYWKA ŚCIEGOWA ELNA SUPERMATIC (POJEDYNCZA)", 3.6, "l", "ISOB")
        self.text(X + 2, Y + 27.8, title2, 3.0, "l", "ISO")
        sx, sy = X + 150, Y + 34
        self.poly([(sx, sy - 2.5), (sx + 7, sy - 4), (sx + 7, sy + 4), (sx, sy + 2.5)], "thin", True)
        self.line(sx - 1.5, sy, sx + 8.5, sy, "axis")
        self.circle(sx + 15, sy, 4, "thin")
        self.circle(sx + 15, sy, 2.5, "thin")
        self.line(sx + 9.5, sy, sx + 20.5, sy, "axis")
        self.text(sx + 23, sy - 1, "E", 3.0, "l", "ISOB")
        cell(X, Y + 18, "Nr rysunku", f"ELNA-KRZ-{nr}", 3.0, "ISOB")
        cell(X + 40, Y + 18, "Opracował", "Claude (wg modelu CAD)")
        cell(X + 110, Y + 18, "Data", DATE)
        cell(X + 140, Y + 18, "Arkusz", f"{sheet_no} / {N_SHEETS}", 3.0, "ISOB")
        cell(X, Y + 10, "Skala", scale)
        cell(X + 40, Y + 10, "Materiał oryginału", "")
        cell(X + 110, Y + 10, "Format", "A3")
        cell(X + 140, Y + 10, "Wymiary", "mm")
        cell(X, Y, "Mierzył", "")
        cell(X + 110, Y, "Data pomiaru", "")
        self.text(X + 41, Y + 5.6, "Przyrząd (suwmiarka, dokładność)", 1.8, "l", "ISOR", GRAY)
        for nm, x, y, w in ((f"s{sheet_no}_material", X + 72, Y + 10.6, 37),
                            (f"s{sheet_no}_mierzyl", X + 1, Y + 0.6, 38),
                            (f"s{sheet_no}_przyrzad", X + 41, Y + 0.6, 68),
                            (f"s{sheet_no}_data", X + 141 - 30, Y + 0.6, 28)):
            self.tf(nm, x, y, w, 5, 8, border=GRAY)
        self.text(X + 141, Y + 5.6, "Stan modelu", 1.8, "l", "ISOR", GRAY)
        self.text(X + 141.5, Y + 1.6, "_elna_measured_common.scad", 2.2)

    def tf(self, name, x, y, w, h, size=9, multiline=False, border=black, tip=""):
        assert name not in self.names, name
        self.names.add(name)
        self.c.acroForm.textfield(
            name=name, tooltip=tip or name, x=x * mm, y=y * mm, width=w * mm, height=h * mm,
            borderWidth=0.5, borderColor=border, fillColor=FIELD_BG, textColor=black,
            fontName="Helvetica", fontSize=size, forceBorder=True,
            fieldFlags="multiline" if multiline else "")

    def para(self, x, y, lines, size=2.6, lead=4.2, font="ISOR"):
        for i, s in enumerate(lines):
            f = font
            if s.startswith("**"):
                s, f = s[2:], "ISOB"
            self.text(x, y - i * lead, s, size, "l", f)
        return y - len(lines) * lead

    def remarks(self, sheet_no, x=24, y=13, w=202, h=24):
        self.text(x, y + h + 1.2, "Uwagi (co było trudne do zmierzenia, co wygląda inaczej niż na rysunku):",
                  2.4, "l", "ISOB")
        self.tf(f"s{sheet_no}_uwagi", x, y, w, h, 9, multiline=True)


# ---------------------------------------------------------------- arkusz 1
def sheet1(c, nr, values, mode, name):
    S = Sheet(c)
    S.frame(1, "3:1 (przekrój), 2:1 (widok)", "Wymiary stałe: przekrój A-A, widok od dołu, cechy dodatkowe", nr)

    # --- przekrój A-A, 3:1; prawa połowa = kierunek szczeliny (0°), lewa = 180°
    s, cx, y0 = 3.0, 140.0, 185.0
    r180 = radius(values[9])
    r0 = radius(values[0])

    def P(r, z):
        return (cx + r * s, y0 + z * s)

    right = [P(CB_R, 0), P(SLOT_R0, 0), P(SLOT_R0, SLOT_DEPTH), P(SLOT_R1, SLOT_DEPTH), P(SLOT_R1, 0),
             P(BODY_R, 0), P(BODY_R, RING_H)]
    if r0 > BODY_R + 0.01:
        right += [P(r0, RING_H), P(r0, LOBE_H), P(BODY_R, LOBE_H)]
    right += [P(BODY_R, TOP_H), P(HOLE_R, TOP_H), P(HOLE_R, CB_H + CONE_H), P(CB_R, CB_H)]
    left = [P(-CB_R, 0), P(-BODY_R, 0), P(-BODY_R, RING_H)]
    if r180 > BODY_R + 0.01:
        left += [P(-r180, RING_H), P(-r180, LOBE_H), P(-BODY_R, LOBE_H)]
    left += [P(-BODY_R, TOP_H), P(-HOLE_R, TOP_H), P(-HOLE_R, CB_H + CONE_H), P(-CB_R, CB_H)]
    for poly in (right, left):
        S.hatch(poly, 1.6, 45)
        S.poly(poly, "thick", True)
    # krawędzie widoczne za płaszczyzną przekroju: obwiednia krzywki roboczej
    S.poly([P(BODY_R, RING_H), P(OVERALL_R, RING_H), P(OVERALL_R, LOBE_H), P(BODY_R, LOBE_H)], "thin")
    S.line(*P(-HOLE_R, CB_H + CONE_H), *P(HOLE_R, CB_H + CONE_H), "thin")
    S.line(*P(-CB_R, CB_H), *P(CB_R, CB_H), "thin")
    S.line(*P(-HOLE_R, 0), *P(-HOLE_R, 0), "thin")
    # napisy na górze (wypukłe) - symbolicznie
    for rr in (-15.5, -12.5, 11.0, 13.5):
        S.poly([P(rr, TOP_H), P(rr, TOP_H + LABEL_H), P(rr + 1.5, TOP_H + LABEL_H), P(rr + 1.5, TOP_H)], "thin")
    S.line(cx, y0 - 6, cx, y0 + TOTAL_H * s + 6, "axis")
    S.text(cx - 64, y0 + 60, "PRZEKRÓJ A-A  (3:1)", 4.0, "l", "ISOB")
    S.text(cx - 64, y0 + 54.5, "płaszczyzna przez oś i szczelinę; prawa strona = pozycja 0 (szczelina),",
           2.4, "l", "ISOR", GRAY)
    S.text(cx - 64, y0 + 51.0, f"lewa = pozycja 9 (180°); krzywka robocza narysowana dla krzywki {nr}",
           2.4, "l", "ISOR", GRAY)

    # wysokości po lewej (łańcuch)
    S.dim_v(y0, y0 + RING_H * s, 60, cx - BODY_R * s, cx - r180 * s, "H1", RING_H, side="l", fy=179, fx=46,
            cad_pos="r")
    S.dim_v(y0 + RING_H * s, y0 + LOBE_H * s, 60, cx - r180 * s, cx - r180 * s, "H2", LOBE_H - RING_H,
            side="l", fy=190.5, fx=46, cad_pos="r")
    S.dim_v(y0 + LOBE_H * s, y0 + TOP_H * s, 60, cx - r180 * s, cx - BODY_R * s, "H3", TOP_H - LOBE_H,
            side="l", fy=202, fx=46, cad_pos="r")
    # wysokości po prawej
    S.dim_v(y0, y0 + TOP_H * s, 212, cx + BODY_R * s, cx + BODY_R * s, "H4", TOP_H, side="r", fy=187,
            cad_pos="r")
    S.dim_v(y0, y0 + TOTAL_H * s, 220, cx + BODY_R * s, cx + 13.5 * s, "H5", TOTAL_H, side="r", fy=208,
            cad_pos="r")
    # szczelina i podtoczenie
    xs = cx + (SLOT_R0 + SLOT_R1) / 2 * s
    S.dim_v(y0, y0 + SLOT_DEPTH * s, xs, None, None, "H6", SLOT_DEPTH, side="r", fx=xs + 4, fy=170,
            cad_pos="r")
    S.line(xs, y0 - 3, xs + 4, 172.5, "thin")
    S.dim_v(y0, y0 + CB_H * s, cx + 21, None, cx + CB_R * s, "H7", CB_H, side="l", fy=199, cad_pos="b")
    S.dim_v(y0, y0 + (CB_H + CONE_H) * s, cx - 19, None, cx - HOLE_R * s, "H8", CB_H + CONE_H, side="r",
            fy=188.5, cad_pos="b")
    # średnice
    S.dim_h(cx - HOLE_R * s, cx + HOLE_R * s, y0 + TOP_H * s + 8, y0 + TOP_H * s, y0 + TOP_H * s, "D1",
            2 * HOLE_R, prefix="Ø")
    S.dim_h(cx - BODY_R * s, cx + BODY_R * s, y0 + TOP_H * s + 18, y0 + TOP_H * s, y0 + TOP_H * s, "D2",
            2 * BODY_R, prefix="Ø")
    S.dim_h(cx - CB_R * s, cx + CB_R * s, y0 - 10, y0, y0, "D3", 2 * CB_R, prefix="Ø", fy=y0 - 9)
    S.dim_h(cx - BODY_R * s, cx + BODY_R * s, y0 - 22, y0, y0, "D4", 2 * BODY_R, prefix="Ø", fy=y0 - 21,
            fx=cx + 25)
    # oznaczenie widoku od dołu
    S.arrow(cx - 45, y0 - 3, 0, 1, 4, 1.2)
    S.line(cx - 45, y0 - 12, cx - 45, y0 - 3, "thin")
    S.text(cx - 43, y0 - 11, "B", 4.0, "l", "ISOB")

    # --- widok od dołu B, 2:1
    s2, bx, by = 2.0, 322.0, 200.0
    pts = [xy(bx, by, s2, a, r, mirror=True) for a, r in profile_polar(values, mode)]
    S.poly(pts, "thick", True)
    S.circle(bx, by, BODY_R * s2, "thin")
    S.circle(bx, by, CB_R * s2, "thick")
    S.circle(bx, by, HOLE_R * s2, "thin")
    S.poly([(bx - SLOT_W / 2 * s2, by + SLOT_R0 * s2), (bx + SLOT_W / 2 * s2, by + SLOT_R0 * s2),
            (bx + SLOT_W / 2 * s2, by + SLOT_R1 * s2), (bx - SLOT_W / 2 * s2, by + SLOT_R1 * s2)], "thick", True)
    S.line(bx - 50, by, bx + 50, by, "axis")
    S.line(bx, by - 50, bx, by + 50, "axis")
    S.text(bx - 48, by + 62, "WIDOK B (OD DOŁU)  2:1", 4.0, "l", "ISOB")
    S.text(bx - 48, by + 57, "szczelina u góry; pozycje liczone od dołu idą przeciwnie do zegara",
           2.4, "l", "ISOR", GRAY)
    S.text(bx - 10, by + 22.6, "A", 3.2, "l", "ISOB")
    S.text(bx + 7, by + 22.6, "A", 3.2, "l", "ISOB")
    # szerokość szczeliny
    S.dim_h(bx - SLOT_W / 2 * s2, bx + SLOT_W / 2 * s2, by + 49, by + SLOT_R1 * s2, by + SLOT_R1 * s2, "W1",
            SLOT_W, fy=by + 50)
    # łańcuch promieniowy przy szczelinie
    xd = bx + 14
    S.dim_v(by + CB_R * s2, by + SLOT_R0 * s2, xd, bx, bx + SLOT_W / 2 * s2, "W2", SLOT_GAP, side="r",
            fy=by + 12, cad_pos="r")
    S.dim_v(by + SLOT_R0 * s2, by + SLOT_R1 * s2, xd, bx + SLOT_W / 2 * s2, bx + SLOT_W / 2 * s2, "W3",
            SLOT_LEN, side="r", fy=by + 22, cad_pos="r")
    S.dim_v(by + SLOT_R1 * s2, by + BODY_R * s2, xd, bx + SLOT_W / 2 * s2, bx, "W4",
            BODY_R - SLOT_R1, side="r", fy=by + 32, cad_pos="r")
    S.text(bx + 30, by - 45, "W2 = od krawędzi podtoczenia D3", 2.2, "l", "ISOR", GRAY)
    S.text(bx + 30, by - 48.5, "W4 = do krawędzi pierścienia D4", 2.2, "l", "ISOR", GRAY)
    S.leader(*xy(bx, by, s2, 225, CB_R), bx - 56, by - 40, "D3b", 2 * CB_R, sd=1, prefix="Ø",
             tip="średnica podtoczenia od dołu (to samo co D3, drugi pomiar)")
    S.text(bx - 56, by - 46, "(drugi pomiar D3, obrócony o 90°)", 2.2, "l", "ISOR", GRAY)

    # --- tabela cech dodatkowych
    tx, ty = 236, 140
    S.text(tx, ty + 4, "CECHY DODATKOWE I DANE KRZYWKI", 3.4, "l", "ISOB")
    rows = [
        ("K_nr", "numer krzywki (z góry)", nr),
        ("K_nazwa", "ścieg / piktogram (słownie)", name),
        ("M1", "masa [g] (waga kuchenna) - zdradza materiał", "-"),
        ("N1", "liczba nacięć na górnym obrzeżu (0 = brak)", "18"),
        ("N2", "szerokość nacięcia", fmt(NOTCH_W)),
        ("N3", "głębokość nacięcia (od górnej powierzchni)", fmt(NOTCH_D)),
        ("F1", "faza/zaokrąglenie górnej krawędzi (0 = ostra)", "0"),
        ("F2", "faza/zaokrąglenie krawędzi krzywki roboczej", "0"),
        ("F3", "faza wejścia otworu od góry", "0"),
        ("Z1", "maszyna: Ø trzpienia, na który wchodzi krzywka", "-"),
        ("Z2", "maszyna: szerokość zabieraka (do szczeliny)", "-"),
        ("Z3", "maszyna: wysokość zabieraka nad podstawą", "-"),
    ]
    rh = 6.6
    for i, (code, desc, cad) in enumerate(rows):
        y = ty - (i + 1) * rh
        S.text(tx, y + 1.7, code, 2.8, "l", "ISOB")
        S.text(tx + 17, y + 1.7, desc, 2.4, "l", "ISOR")
        S.tf(code, tx + 104, y, 34 if code.startswith("K_") else 18, 5.2, 9,
             tip=f"{code} {desc} (CAD {cad})")
        if not code.startswith("K_"):
            S.text(tx + 124, y + 1.7, "CAD " + cad, 2.2, "l", "ISOR", GRAY)
    S.text(tx, ty - len(rows) * rh - 5, "Z1–Z3 tylko jeśli łatwo dostać się do mechanizmu.", 2.2, "l", "ISOR", GRAY)

    # --- instrukcja
    S.para(24, 140, [
        "**JAK MIERZYĆ (arkusz 1)",
        "• Każdy wymiar zmierz 2–3 razy w różnych miejscach i wpisz średnią albo wszystkie wyniki",
        "  oddzielone średnikiem (np. 37,08; 37,12) – program odczytu sam policzy średnią.",
        "• Przecinek albo kropka – obojętne. Nie wiesz, nie da się – zostaw puste i napisz w uwagach.",
        "• H1 = grubość dolnego pierścienia (od dołu do spodu wystającej krzywki roboczej).",
        "• H2 = grubość krzywki roboczej – szczęki suwmiarki na wystającym występie (pozycja wysoka).",
        "• H3 = od wierzchu krzywki roboczej do górnej powierzchni (głębokościomierzem).",
        "• H4 = cała wysokość obok napisów, H5 = wysokość razem z wypukłymi napisami.",
        "• H6 = głębokość szczeliny od dołu (wysuwka głębokościomierza w szczelinę).",
        "• H7 = głębokość podtoczenia (szerszy otwór od dołu), H8 = do końca stożka/przejścia.",
        "• D1 otwór (szczęki wewnętrzne), D2 / D4 średnica korpusu u góry / pierścienia u dołu",
        "  (mierzyć tam, gdzie krzywka robocza nie wystaje, np. przy szczelinie).",
        "• W1–W4 od dołu: szerokość szczeliny i jej położenie promieniowe.",
    ])
    S.remarks(1)


# ---------------------------------------------------------------- arkusz 2
def sheet2(c, nr, values, mode, name):
    S = Sheet(c)
    S.frame(2, "2,5:1", f"Profil roboczy krzywki {nr}: 18 pozycji co 20°", nr)
    s, cx, cy = 2.5, 120.0, 178.0
    pts = [xy(cx, cy, s, a, r) for a, r in profile_polar(values, mode)]
    S.poly(pts, "thick", True)
    S.circle(cx, cy, BODY_R * s, "thin")
    S.circle(cx, cy, HOLE_R * s, "thick")
    S.poly([(cx - SLOT_W / 2 * s, cy + SLOT_R0 * s), (cx + SLOT_W / 2 * s, cy + SLOT_R0 * s),
            (cx + SLOT_W / 2 * s, cy + SLOT_R1 * s), (cx - SLOT_W / 2 * s, cy + SLOT_R1 * s)], "hidden", True)
    for i in range(18):
        a = i * 20
        p1 = xy(cx, cy, s, a, HOLE_R + 0.5)
        p2 = xy(cx, cy, s, a, OVERALL_R + 2.0)
        S.line(*p1, *p2, "axis" if i % 9 == 0 else "thin")
        lp = xy(cx, cy, s, a, OVERALL_R + 4.4)
        S.text(lp[0], lp[1] - 1.3, str(i), 3.4, "c", "ISOB")
        ap = xy(cx, cy, s, a, OVERALL_R + 7.6)
        S.text(ap[0], ap[1] - 1.0, f"{a}°", 2.2, "c", "ISOR", GRAY)
    # strzałka kierunku
    S.arc(cx, cy, (OVERALL_R + 10.5) * s, 52, 78, "thin")
    tip = xy(cx, cy, s, 38, OVERALL_R + 10.5)
    S.arrow(tip[0], tip[1], math.cos(math.radians(38)), -math.sin(math.radians(38)), 3.5, 1.0)
    S.text(cx + 30, cy + 76, "kolejne pozycje zgodnie z ruchem wskazówek zegara", 2.4, "l", "ISOR", GRAY)
    S.text(cx - 95, cy + 92, "WIDOK Z GÓRY (NAPISY DO GÓRY)  2,5:1", 4.0, "l", "ISOB")
    S.text(cx - 95, cy + 86.5, "pozycja 0 = kierunek szczeliny (szczelina narysowana przerywaną)",
           2.4, "l", "ISOR", GRAY)
    # przykład pomiaru a na pozycji 2
    a = 40
    pin = xy(cx, cy, s, a, HOLE_R)
    pout = xy(cx, cy, s, a, radius(values[2]))
    S.line(*pin, *pout, "thin")
    d = (math.sin(math.radians(a)), math.cos(math.radians(a)))
    S.arrow(pin[0], pin[1], -d[0], -d[1])
    S.arrow(pout[0], pout[1], d[0], d[1])
    mid = xy(cx, cy, s, a, (HOLE_R + radius(values[2])) / 2)
    S.text(mid[0] + 2, mid[1] + 1, "a2", 3.2, "l", "ISOB")
    # przykład M na pozycjach 4 i 13
    q1 = xy(cx, cy, s, 80, radius(values[4]))
    q2 = xy(cx, cy, s, 260, radius(values[13]))
    S.line(*q1, *q2, "thin")
    u = (q1[0] - q2[0], q1[1] - q2[1])
    S.arrow(q1[0], q1[1], u[0], u[1])
    S.arrow(q2[0], q2[1], -u[0], -u[1])
    S.text(cx - 30, cy - 9.5, "M4 (poz. 4 i 13)", 2.8, "l", "ISOB")

    # --- tabela a0..a17
    tx, ty = 236, 270
    S.text(tx, ty + 3, "GRUBOŚĆ ŚCIANKI  a = od ścianki otworu D1 do krawędzi krzywki roboczej", 3.0,
           "l", "ISOB")
    S.text(tx, ty - 2, f"CAD dla krzywki {nr}: R = promień krawędzi, a = R − {fmt(HOLE_R)}", 2.2, "l",
           "ISOR", GRAY)
    col_w, rh = 86, 9.0
    for col in range(2):
        x0 = tx + col * col_w
        S.text(x0, ty - 8, "poz.", 2.4, "l", "ISOB")
        S.text(x0 + 10, ty - 8, "kąt", 2.4, "l", "ISOB")
        S.text(x0 + 22, ty - 8, "a zmierzone", 2.4, "l", "ISOB")
        S.text(x0 + 56, ty - 8, "CAD a / R", 2.4, "l", "ISOB")
        for k in range(9):
            i = col * 9 + k
            y = ty - 17 - k * rh
            r = radius(values[i])
            S.text(x0 + 2, y + 1.6, str(i), 3.2, "l", "ISOB")
            S.text(x0 + 10, y + 1.6, f"{i * 20}°", 2.6, "l", "ISOR")
            S.tf(f"a{i}", x0 + 22, y, 30, 6, 10, tip=f"a{i} pozycja {i} ({i * 20}°) (CAD {r - HOLE_R:.2f})")
            S.text(x0 + 56, y + 1.6, f"{fmt(r - HOLE_R)} / {fmt(r)}", 2.6, "l", "ISOR", GRAY)
    # --- tabela M
    my = ty - 17 - 9 * rh - 10
    S.text(tx, my + 2, "ŚREDNICA PRZEZ KRZYWKĘ ROBOCZĄ  M = R(poz. i) + R(poz. i+9)", 3.0, "l", "ISOB")
    for k in range(9):
        col, row = k % 3, k // 3
        x0 = tx + col * 57
        y = my - 10 - row * 9
        m = radius(values[k]) + radius(values[k + 9])
        S.text(x0, y + 1.6, f"M{k}", 3.0, "l", "ISOB")
        S.text(x0 + 7.5, y + 1.6, f"{k}/{k + 9}", 2.2, "l", "ISOR", GRAY)
        S.tf(f"M{k}", x0 + 17, y, 22, 6, 10, tip=f"M{k} pozycje {k} i {k + 9} (CAD {m:.2f})")
        S.text(x0 + 40, y + 1.6, fmt(m), 2.4, "l", "ISOR", GRAY)

    S.para(24, 82, [
        "**JAK MIERZYĆ PROFIL (arkusz 2)",
        "• Krzywka napisami do góry, szczelina (od spodu) wyznacza pozycję 0. Pozycje co 20° – pomagają",
        "  nacięcia na górnym obrzeżu (jeśli są) albo wydruk arkusza 3 jako tarcza pod krzywką.",
        "• a: końcówka szczęki zewnętrznej w otworze, dociśnięta do ścianki po stronie pozycji, druga",
        "  szczęka na krawędzi krzywki roboczej (wystający dolny występ). Suwmiarka promieniowo.",
        "• M: szczęki zewnętrzne w poprzek krzywki roboczej, przez pozycje i oraz i+9 (przez środek).",
        "• Na zboczach (między wysoką a niską pozycją) pomiar jest niepewny – zaznacz to w uwagach.",
    ])
    S.remarks(2)


# ---------------------------------------------------------------- arkusz 3
def sheet3(c, nr, values, mode, name):
    S = Sheet(c)
    S.frame(3, "1:1 – DRUKOWAĆ W RZECZYWISTYM ROZMIARZE", f"Nakładka 1:1 i skan / zdjęcie krzywki {nr}", nr)
    cx, cy = 115.0, 185.0
    pts = [xy(cx, cy, 1, a, r) for a, r in profile_polar(values, mode)]
    S.poly(pts, "thick", True)
    S.circle(cx, cy, BODY_R, "thin")
    S.circle(cx, cy, HOLE_R, "thin")
    S.poly([(cx - SLOT_W / 2, cy + SLOT_R0), (cx + SLOT_W / 2, cy + SLOT_R0),
            (cx + SLOT_W / 2, cy + SLOT_R1), (cx - SLOT_W / 2, cy + SLOT_R1)], "hidden", True)
    S.line(cx - 4, cy, cx + 4, cy, "thin")
    S.line(cx, cy - 4, cx, cy + 4, "thin")
    for i in range(18):
        a = i * 20
        p1 = xy(cx, cy, 1, a, OVERALL_R + 1.5)
        p2 = xy(cx, cy, 1, a, OVERALL_R + 12)
        S.line(*p1, *p2, "thin")
        lp = xy(cx, cy, 1, a, OVERALL_R + 15.5)
        S.text(lp[0], lp[1] - 1.2, str(i), 3.2, "c", "ISOB")
    S.text(cx - 85, cy + 85, "NAKŁADKA 1:1 – krzywka napisami do góry, otwór na krzyżyku,", 3.2, "l", "ISOB")
    S.text(cx - 85, cy + 79.5, "szczelina (od spodu) w stronę pozycji 0. Gruba linia = obecny model CAD.",
           3.2, "l", "ISOB")
    # podziałki kontrolne 100 mm
    def ruler(x0, y0, horizontal):
        for k in range(101):
            L = 5 if k % 10 == 0 else (3.5 if k % 5 == 0 else 2)
            if horizontal:
                S.line(x0 + k, y0, x0 + k, y0 + L, "thin")
                if k % 10 == 0:
                    S.text(x0 + k, y0 + 6.2, str(k), 2.2, "c", "ISOR")
            else:
                S.line(x0, y0 + k, x0 - L, y0 + k, "thin")
                if k % 10 == 0:
                    S.text(x0 - 7.5, y0 + k - 0.8, str(k), 2.2, "c", "ISOR")
        if horizontal:
            S.line(x0, y0, x0 + 100, y0, "thin")
        else:
            S.line(x0, y0, x0, y0 + 100, "thin")

    ruler(72, 100, True)
    ruler(197, 125, False)
    S.field("P1", 122, 90, "100,00", fw=18)
    S.text(85, 85.5, "P1 = zmierzona suwmiarką długość podziałki poziomej 0–100", 2.2, "l", "ISOR", GRAY)
    S.field("P2", 197, 115, "100,00", fw=18, anchor="r")
    S.text(150, 110.5, "P2 = podziałka pionowa", 2.2, "l", "ISOR", GRAY)

    # instrukcja i pola po prawej
    y = S.para(236, 272, [
        "**1. SPRAWDŹ WYDRUK",
        "Drukuj w „Rzeczywistym rozmiarze / 100 %” (bez dopasowania do strony).",
        "Na A4: też „100 %”, wyśrodkowane – nakładka i obie podziałki się zmieszczą.",
        "Zmierz podziałki i wpisz P1, P2. Inna wartość niż 100 = wydruk przeskalowany.",
        "",
        "**2. NAKŁADKA",
        "Połóż krzywkę napisami do góry na nakładce, otwór na krzyżyku, szczelina na poz. 0.",
        "Patrz pionowo z góry: gdzie krawędź krzywki roboczej odstaje od grubej linii?",
        "Wpisz pozycje i szacunek, np. „4 +0,5; 5 +0,3; 13 −0,2” (+ = oryginał większy).",
        "",
        "**3A. SKAN (najlepiej)",
        "Skaner płaski 600 dpi, kolor. Krzywka napisami do GÓRY (spodem na szybie),",
        "obok na szybie wycięta podziałka 0–100 z tego arkusza albo stalowa linijka.",
        "Przykryj ciemną kartką (kontrast z jasną krzywką) – albo jasną, gdy krzywka ciemna.",
        "Drugi skan po obróceniu krzywki o ok. 90°. Pliki: elna_kNN_skan1.png, ..._skan2.png.",
        "",
        "**3B. ZDJĘCIE (gdy nie ma skanera)",
        "Krzywka na nakładce (jak w p. 2), telefon pionowo nad krzywką na wysokości ok. 40 cm,",
        "zoom 2×, bez lampy błyskowej, cały arkusz z podziałkami w kadrze. 3 zdjęcia.",
        "Drugi zestaw: krzywka odwrócona spodem do góry (widać szczelinę i podtoczenie).",
        "",
        "**4. GDZIE ZAPISAĆ",
        "Wypełniony PDF i skany/zdjęcia do folderu repo krzywki-do-elny/pomiary/",
        "(albo na Dysk: CLAUDE-duze-pliki/projekty/krzywki-do-elny/pomiary/).",
    ], size=2.6, lead=4.3)
    y -= 4
    S.text(236, y, "Nakładka: pozycje, gdzie krawędź odstaje (poz. odchyłka mm):", 2.6, "l", "ISOB")
    S.tf("nakladka", 236, y - 15, 170, 12, 9, multiline=True)
    y -= 22
    S.text(236, y, "Sposób (skan / zdjęcie), rozdzielczość, nazwy plików:", 2.6, "l", "ISOB")
    S.tf("skan", 236, y - 15, 170, 12, 9, multiline=True)
    S.remarks(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--krzywka", default="03", help="numer krzywki do wartości CAD (01..34)")
    args = ap.parse_args()
    nr = f"{int(args.krzywka):02d}"
    values, mode, name = load_cam(nr)
    out_dir = os.path.join(ROOT, "docs", "pomiary")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"rysunek_pomiarowy_ELNA_k{nr}.pdf")
    c = canvas.Canvas(out, pagesize=(PAGE_W * mm, PAGE_H * mm))
    c.setTitle(f"Krzywka Elna Supermatic {nr} - rysunek do pomiarów")
    c.setAuthor("krzywki-do-elny")
    c.setSubject("Rysunek z polami do wpisania wymiarów zmierzonych na oryginalnej krzywce")
    for fn in (sheet1, sheet2, sheet3):
        fn(c, nr, values, mode, name)
        c.showPage()
    c.save()
    print("zapisano", out)


if __name__ == "__main__":
    main()
