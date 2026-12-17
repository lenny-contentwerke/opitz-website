# Rechnet alle noch fehlenden Raumbilder nach quellen/render (fertige werden übersprungen). Im Projektordner starten:
#   PH=ORDNER_MIT_POLYHAVEN_DATEIEN bash quellen/weiter.sh PFAD_ZU_PYTHON_MIT_BPY
# Danach: python quellen/bilder.py quellen/render opitz-entwurf
export SPP=${SPP:-28} PYTHONIOENCODING=utf8
python quellen/beiwerk.py quellen/render opitz-entwurf
M=""; for i in 0 1 2 3 4 5 6; do M="$M B:m$i:tag B:m$i:abend B:mm$i"; done
"$1" quellen/raum.py quellen/render geo S:rolle S:kelle A:quer:7 A:quer:0 A:quer:1 A:quer:2 A:quer:3 A:quer:4 A:quer:5 A:quer:6 B:maske B:roh:tag B:roh:abend B:fertig:tag B:fertig:abend $M A:hoch:0 A:hoch:1 A:hoch:2 A:hoch:3 A:hoch:4 A:hoch:5 A:hoch:6 A:hoch:7 2>&1 | grep --line-buffered "FERTIG\|Error\|Traceback"
