#!/bin/bash
# All final photographs, one after another; finished ones are skipped, so it can be stopped and started again.
cd "$(dirname "$0")"; mkdir -p out/foto/gata
quiet() { grep -E "Error|error|scene|evening|KB|perete|peak"; }
one() { [ -f "out/foto/gata/$1-$2" ] || { python3 foto.py "$1" --shape "$2" --samples "${3:-72}" --noise 0.018 2>&1 | quiet && touch "out/foto/gata/$1-$2"; date +%H:%M; }; }
part() { [ -f "out/foto/gata/$1" ] || { python3 strat.py "$1" 2>&1 | quiet && touch "out/foto/gata/$1"; date +%H:%M; }; }
one salon landscape; one salon portrait
part perete; part lab; part lab-lampi
for r in masa pat citit noapte; do one $r landscape; one $r portrait; done
part leagan
for r in c_sfera_twist c_trio c_litofanie c_sfera_ribbed c_twist c_sfera_wave c_ribbed c_wave; do one $r card; done
python3 -c "import developare; developare.manifest()"
