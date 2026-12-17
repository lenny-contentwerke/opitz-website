# Opitz Ausbau: Website

One-Pager für die Opitz Ausbaugesellschaft mbH in Schmölln. Reines HTML, CSS und JavaScript, keine Abhängigkeiten, keine Aufrufe an fremde Server.

Beim Scrollen entsteht ein Empfangsraum vom Rohbau bis zur Übergabe. Das Anfrageformular baut danach den Raum des Besuchers aus: Branche, Gewerke, Zeitraum, Name an der Wand, zum Schluss geht das Licht an.

| Ordner | Inhalt |
| --- | --- |
| `opitz-entwurf/` | Die fertige Seite. Dieser Ordner wird veröffentlicht. |
| `quellen/` | Texte und Daten (`build.py`), 3D-Räume (`raum.py`), Bildaufbereitung (`bilder.py`), Prüfskripte (`test/`) |

## Ansehen

    python -m http.server 4173 --directory opitz-entwurf

Danach http://localhost:4173 öffnen.

## Ändern

Siehe [quellen/LIESMICH.md](quellen/LIESMICH.md).

## Veröffentlichen

Vorschau: https://lenny-contentwerke.github.io/opitz-website/ (GitHub Pages, Zweig `gh-pages`). Nach Änderungen auf `main` neu hochladen:

    git subtree push --prefix opitz-entwurf origin gh-pages

GitHub Pages kann keine Formulare verschicken, dort erscheint deshalb der Entwurfshinweis. Für den Livegang ist Netlify vorbereitet: `netlify.toml` zeigt auf `opitz-entwurf/`. Die Seite ist noch mit `noindex` für Suchmaschinen gesperrt, siehe „Vor dem Livegang“ in der Anleitung.

## Fremdes Material

Holz-, Putz-, Beton-, Ziegel- und Stoffoberflächen, einzelne Möbel, Pflanzen und das Außenpanorama in den Raumbildern stammen von [Poly Haven](https://polyhaven.com) (CC0). Schrift: Inter (SIL Open Font License). Fotos und Logo gehören der Opitz Ausbaugesellschaft mbH.
