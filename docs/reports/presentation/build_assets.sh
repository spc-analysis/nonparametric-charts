#!/usr/bin/env bash
# Пересборка PNG-ассетов презентации из исходников assets_src/*.tex.
# Запуск из корня репозитория:
#   bash docs/reports/presentation/build_assets.sh
# Требуется: TeX Live (standalone, booktabs, tikz), poppler-utils,
# ImageMagick 7 (magick), шрифты T2A (для кириллицы).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
src="$here/assets_src"
out="$here/assets"
plots="$here/../../../results/experiments/optimization"
bld="$(mktemp -d)"
trap 'rm -rf "$bld"' EXIT
mkdir -p "$out"
cd "$src"
export TEXINPUTS="$src:"

for f in *.tex; do
  case "$f" in
    preamble_common.tex|optimization_mc_macros.tex) continue ;;
  esac
  base="${f%.tex}"
  pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$bld" "$f" >/dev/null
  pdftoppm -png -r 300 -singlefile "$bld/$base.pdf" "$out/$base"
  magick "$out/$base.png" -background white -flatten -trim +repage \
          -bordercolor white -border 14 "png24:$out/${base}_white.png"
  echo "ok: $base"
done

for name in data time complexity; do
  cp "$plots/fig_$name.png" "$out/plot_$name.png"
done
echo "готово: $out"
