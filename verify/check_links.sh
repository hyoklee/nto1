#!/bin/bash
# Lint: every relative markdown link in the repo resolves, and every wiki page
# is listed in wiki/index.md.
REPO=$(cd "$(dirname "$0")/.." && pwd)
bad=0
for f in $REPO/README.md $REPO/cae/README.md $REPO/verify/README.md $REPO/wiki/*.md; do
  dir=$(dirname "$f")
  for link in $(grep -o '\]([^)]*)' "$f" | sed 's/^](//; s/)$//' | grep -v -E '^(https?:|#|mailto:|file.md$)'); do
    target="$dir/${link%%#*}"
    if [ ! -e "$target" ]; then echo "BROKEN ${f#$REPO/}: $link"; bad=$((bad+1)); fi
  done
done
for p in $REPO/wiki/*.md; do
  b=$(basename $p)
  [ $b = index.md ] && continue
  grep -q "($b)" $REPO/wiki/index.md || { echo "NOT IN INDEX: $b"; bad=$((bad+1)); }
done
echo "pages: $(ls $REPO/wiki/*.md | wc -l); problems: $bad"
exit $bad
