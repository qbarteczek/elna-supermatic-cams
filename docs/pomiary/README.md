# Pomiary oryginalnej krzywki Elna Supermatic

Wymiary w modelu (`models/measured_parametric_single_v1/_elna_measured_common.scad`) pochodzą z cudzego pliku
STL (`ElnaSupermaticZizagCamWhole.stl`), a nie z pomiaru prawdziwej krzywki. Profile 01–34 (oprócz 03)
mają status `candidate`. Ten folder służy do sprawdzenia modelu suwmiarką i skanem na oryginale. Przy
bębnach Husqvarny 21 tak samo wyszły różnice do 1 mm.

## Formularz

`rysunek_pomiarowy_ELNA_k03.pdf` to 3 arkusze A3 z polami do wpisania wartości (żółte). Wypełnia się je
w dowolnym czytniku PDF: Edge, Firefox, Chrome, Acrobat Reader albo Okular. Przy każdym polu jest szara
wartość z obecnego modelu.

| Arkusz | Co jest na arkuszu |
|---|---|
| 1 | przekrój A-A przez szczelinę (H1–H8, D1–D4), widok od dołu (szczelina W1–W4, D3b), cechy dodatkowe (numer, masa, nacięcia N1–N3, fazy F1–F3, zabierak w maszynie Z1–Z3) |
| 2 | profil roboczy: grubość ścianki a0–a17 (od ścianki otworu do krawędzi, co 20°), średnice M0–M8 przez pozycje i oraz i+9 |
| 3 | nakładka 1:1 z podziałkami P1/P2 (sprawdzenie skali wydruku) + instrukcja skanu albo zdjęcia |

Wartości CAD na arkuszu 2 dotyczą krzywki 03. Dla innej krzywki wygeneruj arkusze z jej wartościami:

```
python tools/rysunek/rysunek_pomiarowy.py --krzywka 13
```

## Co oddać

Zapisz w folderze `pomiary/` (w katalogu głównym repo):
- wypełniony PDF, np. `pomiary/rysunek_pomiarowy_ELNA_k03_zwymiarowany.pdf`,
- skany albo zdjęcia: `pomiary/elna_k03_skan1.png`, `..._skan2.png` (zdjęcia: `elna_k03_foto1.jpg` itd.).

Potem wykonaj commit i `git push origin` w tym repo, a w workspace uruchom `sync.ps1`
(na Linuksie `sync.sh`).

## Dalsze kroki dla Claude (gdy pomiary są w repo)

1. Odczytaj pomiary: `python tools/rysunek/odczytaj_pomiary.py pomiary/<wypełniony>.pdf`. Skrypt wypisze
   różnice względem CAD, kontrolę spójności (H1+H2+H3=H4, M=R(i)+R(i+9), D3=D3b, skala P1/P2)
   i zapisze `_pomiary.json`.
2. Skany: wykryj krawędź krzywki roboczej, policz skalę z podziałki, wyznacz R(kąt) co 2°
   i porównaj z `a0..a17` oraz z profilem CAD. Pokaż użytkownikowi nakładkę skan/CAD (obraz w
   odpowiedzi i otwarty na ekranie). Skan „napisami do góry, spodem na szybie” to widok od dołu,
   więc jest lustrzanym odbiciem widoku z arkusza 2.
3. Ustalone wymiary zapisz w `pomiary/geometria_uzgodniona.json` (jak w krzywki-do-husqvarna), a sporne
   omów z użytkownikiem.
4. Popraw `_elna_measured_common.scad` i stałe w `index.html` (OVERALL_R, BASE_R, CENTER_HOLE_R,
   COUNTERBORE_*, TRANSPORT_*, LOBE_H, RING_H, TOTAL_H, BODY_TOP_H) oraz skok (throw) w profilach.
   Następnie przebuduj STL (`tools/render_all_stls.sh` / `tools/regenerate_scad.py`), uruchom
   `tools/verify_stls.py` i zaktualizuj `docs/DIMENSIONS_*`/`STATUS.md` (krzywka 03 → zmierzona).
5. Commit, `git push origin`, sprawdź GitHub Pages (aplikacja w `index.html`).

Środowisko: `python -m venv .venv` + `pip install -r tools/rysunek/requirements.txt`
(reportlab, pymupdf).
