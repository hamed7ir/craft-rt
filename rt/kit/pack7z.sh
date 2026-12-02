#!/bin/sh
# Craft RT (from VLC RT's scripts/pack7z.sh): pack a kit folder as small as 7-Zip can (his rule 12-01: "most smallest
# with 7zip and solid block size solid"): 7z, LZMA2 ultra (-mx=9, 273 fast bytes), ONE solid block (-ms=on), one
# thread (multi-thread LZMA2 splits the stream = bigger). Tries the ARM Thumb branch filter (ARMT, helps ARM32 exe/dll)
# against 7-Zip's default filter choice and keeps the smaller one (the other goes to F:\craft-rt\trash\pack7z). Then
# tests the archive.
#   sh /f/craft-rt/rt/kit/pack7z.sh <kit folder> <out.7z>
K=${1:?kit folder}; O=${2:?out.7z}
Z="/c/Program Files/7-Zip/7z.exe"
[ -e "$O" ] && { echo "$O exists"; exit 1; }
N=$(basename "$K")
OW=$(cd "$(dirname "$O")" && pwd -W)/$(basename "$O")
T1="$OW.armt.tmp"; T2="$OW.auto.tmp"
(cd "$(dirname "$K")" && "$Z" a -t7z -mx=9 -mfb=273 -ms=on -mmt=1 -mf=ARMT "$T1" "$N" > /dev/null) || { echo "7z ARMT failed"; exit 1; }
(cd "$(dirname "$K")" && "$Z" a -t7z -mx=9 -mfb=273 -ms=on -mmt=1 "$T2" "$N" > /dev/null) || { echo "7z default failed"; exit 1; }
s1=$(stat -c %s "$T1"); s2=$(stat -c %s "$T2")
if [ "$s1" -le "$s2" ]; then keep=$T1; other=$T2; how=ARMT; else keep=$T2; other=$T1; how=default; fi
mv "$keep" "$OW"
mkdir -p /f/craft-rt/trash/pack7z && mv "$other" /f/craft-rt/trash/pack7z/
"$Z" t "$OW" > /dev/null || { echo "7z test FAILED"; exit 1; }
echo "$OW: $(stat -c %s "$OW") bytes ($how filter; ARMT $s1, default $s2), test ok, sha256 $(sha256sum "$OW" | cut -c1-64)"
