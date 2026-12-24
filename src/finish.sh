#!/bin/zsh
# Paint a country to its end: check, put what is left in the next layer, paint, check, build the page. usage: finish.sh <country>
cd "${0:A:h}/.." || exit 1
c=$1; G=gen/$c; P=.venv/bin/python; n=1
[ -f countries/$c/layer1.txt ] || { print '{"items":[]}' > $G/loc0.json; $P src/place.py $c pool.txt $G/loc0.json 1 || exit 1; }
while [ -f countries/$c/layer$((n+1)).txt ]; do n=$((n+1)); done
while :; do
  [ -f $G/L$n.jpg ] || $P src/build.py $c $n || exit 1
  [ -f $G/loc$n.json ] || $P src/locate.py $c $G/L$n.jpg $G/loc$n.json || exit 1
  $P src/rest.py $c pool.txt $G/loc$n.json; left=$(wc -l < countries/$c/pool_rest.txt)
  if (( left < 4 || n >= 3 )); then break; fi
  $P src/place.py $c pool_rest.txt $G/loc$n.json $((n+1)) $((n == 1 ? 0.85 : 0.75)) || exit 1
  n=$((n+1))
done
$P src/tiles.py $c $G/L$n.jpg $G/loc$n.json && echo "FINISHED $c layers $n left $left"
