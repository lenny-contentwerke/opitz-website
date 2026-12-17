# Opitz-Entwurf ändern

## Texte, Projekte, Leistungen
Alles steht oben in `build.py`: Gewerke (`L`), Fragen (`FAQ`), Branchen mit Beispielprojekten (`BR`),
Projekte (`PRO`, `GROSS`, `MEHR`), Vorteile für Bewerber (`B`), Texte zum Scroll-Teil (`PH`), Orte auf der Karte (`ORTE`).
Danach im Projektordner:

    python quellen/build.py opitz-entwurf

`index.html`, `llms.txt`, `robots.txt` und `sitemap.xml` werden dabei neu geschrieben. Änderungen direkt in diesen Dateien gehen verloren.

## Aussehen
- `opitz-entwurf/style.css`: Farben, Radien und die drei Glas-Stufen stehen als Variablen am Anfang
- `opitz-entwurf/js/app.js`: Formular, Wasserwaage, Galerie, Karte, Regler
- `opitz-entwurf/js/raum.js`: setzt die Raumbilder beim Scrollen und im Formular zusammen

## Scrollen
Mausrad und Touchpad laufen über eine gedämpfte Feder (`Gleiten` in `app.js`), damit aus einzelnen Rasten eine durchgehende Bewegung wird. Wer mitten in einem Bauschritt anhält, sieht ihn zu Ende laufen. Die Ruhepunkte stehen in `ENDE`, der Beginn der Schritte in `ANFANG`, beide als Anteil der Scrollstrecke. Sie müssen zu `PH` in `raum.js` passen.
Tempo: `g.w` (höher = direkter). Wer im Betriebssystem weniger Bewegung eingestellt hat, bekommt das normale Scrollen.

## 3D-Räume neu rechnen
Nur nötig, wenn sich Möbel, Wandfarbe oder Licht ändern sollen. Braucht Python 3.13 mit `bpy` 5.3.1 (Blender), `numpy` und `pillow`.
Das Logo muss als `logo.png` in `quellen/render` liegen. Ein Bild dauert auf einem normalen Laptop 2 bis 5 Minuten, alle zusammen rund 2 Stunden.

Die Foto-Oberflächen und einige Möbel kommen von polyhaven.com (CC0) und liegen nicht im Repository.
`PH` zeigt auf den Ordner mit `tex/NAME_Diffuse.jpg` usw., `mod/NAME/NAME.gltf` und `hdri/stuttgart_suburbs.hdr`. Welche Dateien gebraucht werden, steht in `poly_haven.json`.

    PH=ORDNER bash quellen/weiter.sh PFAD_ZU_PYTHON_MIT_BPY
    python quellen/bilder.py quellen/render opitz-entwurf

`weiter.sh` überspringt fertige Bilder. Zum Neurechnen das jeweilige PNG in `quellen/render` löschen.
Für schnelle Proben vorher `SK=.5 SPP=10` setzen und einen anderen Ausgabeordner nehmen.
Die gerahmten Fotos, das Fluchtwegschild und die Bildschirminhalte in den Räumen erzeugt `beiwerk.py`.

## Vor dem Livegang
- Zeile mit `noindex` in `build.py` entfernen
- Impressum und Datenschutz auf die neue Seite übernehmen
- Formular einmal auf Netlify testen (lokal wird nichts verschickt)
