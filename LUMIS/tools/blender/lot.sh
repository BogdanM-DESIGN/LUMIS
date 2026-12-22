#!/bin/bash
# All final photographs, one after another; finished ones are skipped, so it can be stopped and started again.
cd "$(dirname "$0")"; mkdir -p out/foto/gata
one() { [ -f "out/foto/gata/$1-$2" ] || { python3 foto.py "$1" --shape "$2" --samples "$3" --noise 0.018 2>&1 | grep -E "Error|scene|evening" && touch "out/foto/gata/$1-$2"; date +%H:%M; }; }
for r in ${1:-salon masa pat citit noapte}; do one $r landscape 72; one $r portrait 72; done
for r in ${2:-c_sfera_twist c_trio c_litofanie c_sfera_ribbed c_twist c_sfera_wave c_ribbed c_wave}; do one $r card 72; done
