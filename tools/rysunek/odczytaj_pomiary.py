# -*- coding: utf-8 -*-
"""Odczyt wypełnionego rysunku pomiarowego krzywki Elna i porównanie z modelem CAD.

1. Wypisuje każde wypełnione pole: wpisany tekst, pomiar (średnia, gdy wpisano kilka liczb
   „a; b; c” albo zakres „a-b”), wartość CAD z podpowiedzi pola i różnicę.
2. Sprawdza spójność pomiarów między sobą:
   - H1 + H2 + H3 = H4 (wysokości łańcuchem),
   - R(poz.) = a + D1/2 oraz M(i) = R(i) + R(i+9) (dwa niezależne pomiary profilu),
   - D3 i D3b (to samo podtoczenie mierzone dwa razy), P1/P2 (skala wydruku arkusza 3).
3. Zapisuje <plik>_pomiary.json obok PDF (pola + promienie R0..R17 + wyniki kontroli).

Uruchomienie:  python tools/rysunek/odczytaj_pomiary.py pomiary/<wypełniony>.pdf
Wymaga:        pymupdf
"""
import json
import os
import re
import sys

import pymupdf

NUM = re.compile(r"(?:(?<!\d)-)?\d+(?:[.,]\d+)?")


def mean_of(text):
    nums = [float(n.replace(",", ".")) for n in NUM.findall(text)]
    return sum(nums) / len(nums) if nums else None


def f(v):
    return "" if v is None else f"{v:.2f}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    doc = pymupdf.open(path)
    fields = {}
    print(f"{'pole':<12}{'pomiar':>9}{'CAD':>9}{'różnica':>9}  wpisano")
    for page in doc:
        for w in page.widgets():
            val = (w.field_value or "").strip()
            if not val:
                continue
            m = re.search(r"\(CAD ([^)]*)\)", w.field_label or "")
            cad = mean_of(m.group(1)) if m else None
            # pola opisowe (uwagi, nazwa, nakładka...) bez liczenia średniej
            descriptive = w.field_name.startswith(("s1_", "s2_", "s3_", "K_")) or w.field_name in (
                "nakladka", "skan")
            meas = None if descriptive else mean_of(val)
            diff = meas - cad if meas is not None and cad is not None else None
            print(f"{w.field_name:<12}{f(meas):>9}{f(cad):>9}{f(diff):>9}  {val}")
            fields[w.field_name] = dict(wpisano=val, pomiar=meas, cad=cad)
    if not fields:
        print("(brak wypełnionych pól)")
        return

    g = lambda k: fields.get(k, {}).get("pomiar")
    checks = []

    def chk(name, a, b, tol):
        if a is None or b is None:
            return
        d = a - b
        checks.append(dict(kontrola=name, a=a, b=b, roznica=d, ok=abs(d) <= tol))

    h = [g("H1"), g("H2"), g("H3")]
    if None not in h:
        chk("H1+H2+H3 = H4", sum(h), g("H4"), 0.1)
    chk("D3 = D3b", g("D3"), g("D3b"), 0.1)
    chk("D2 = D4 (korpus = pierścień?)", g("D2"), g("D4"), 0.15)
    for k in ("P1", "P2"):
        chk(f"{k} = 100 (skala wydruku)", g(k), 100.0, 0.5)

    hole_r = g("D1") / 2 if g("D1") is not None else None
    radii = {}
    if hole_r is not None:
        for i in range(18):
            if g(f"a{i}") is not None:
                radii[i] = g(f"a{i}") + hole_r
        for i in range(9):
            if i in radii and i + 9 in radii:
                chk(f"M{i} = R{i} + R{i + 9}", radii[i] + radii[i + 9], g(f"M{i}"), 0.15)
    if checks:
        print("\nKONTROLA SPÓJNOŚCI")
        for c in checks:
            print(f"  {'OK ' if c['ok'] else '!! '}{c['kontrola']:<32} {c['a']:8.2f} {c['b']:8.2f}"
                  f"  różnica {c['roznica']:+.2f}")
    if radii:
        print("\nPROMIENIE KRAWĘDZI R = a + D1/2:")
        print("  " + "  ".join(f"{i}:{r:.2f}" for i, r in sorted(radii.items())))

    js = os.path.splitext(path)[0] + "_pomiary.json"
    with open(js, "w", encoding="utf-8") as fh:
        json.dump(dict(pola=fields, promienie=radii, kontrola=checks), fh, ensure_ascii=False, indent=1)
    print(f"\nzapisano {js}")


if __name__ == "__main__":
    main()
