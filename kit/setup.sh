#!/usr/bin/env bash
# Installs the brand fonts (Inter for charte v5, Plus Jakarta Sans for older renders, from npm — reachable in Claude cloud environments) into kit/fonts.
# Chromium, Pillow and Jinja2 are preinstalled in the cloud environment; Python Playwright is installed if missing.
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
( cd "$TMP" && npm init -y >/dev/null 2>&1 && npm install --silent @fontsource/plus-jakarta-sans@5.3.0 @fontsource/inter@5.2.8 @fontsource/playfair-display@5.2.8 @fontsource/outfit@5.2.8 @fontsource/cormorant-garamond@5.2.11 )
mkdir -p "$KIT/fonts"
for w in 400 500 600 700 800; do
  cp "$TMP/node_modules/@fontsource/plus-jakarta-sans/files/plus-jakarta-sans-latin-$w-normal.woff2" "$KIT/fonts/"
  cp "$TMP/node_modules/@fontsource/plus-jakarta-sans/files/plus-jakarta-sans-latin-ext-$w-normal.woff2" "$KIT/fonts/"
  cp "$TMP/node_modules/@fontsource/inter/files/inter-latin-$w-normal.woff2" "$KIT/fonts/"      # charte v5
  cp "$TMP/node_modules/@fontsource/inter/files/inter-latin-ext-$w-normal.woff2" "$KIT/fonts/"
done
for w in 500 600 700; do for s in normal italic; do for r in latin latin-ext; do  # charte v6 premium: serif titles
  cp "$TMP/node_modules/@fontsource/playfair-display/files/playfair-display-$r-$w-$s.woff2" "$KIT/fonts/"
done; done; done
for w in 300 400 500 600 700; do for r in latin latin-ext; do  # charte v8 premium : Outfit (titres, texte)
  cp "$TMP/node_modules/@fontsource/outfit/files/outfit-$r-$w-normal.woff2" "$KIT/fonts/"
done; done
for w in 500 600; do for s in normal italic; do for r in latin latin-ext; do  # charte v8 : Cormorant (citations, logo)
  cp "$TMP/node_modules/@fontsource/cormorant-garamond/files/cormorant-garamond-$r-$w-$s.woff2" "$KIT/fonts/"
done; done; done
rm -rf "$TMP"
# Python Playwright is not always preinstalled: install the version matching the preinstalled Chromium
# (same version as the Node package, which ships with the browser in /opt/pw-browsers).
if ! python3 -c "import playwright" 2>/dev/null; then
  V="$(node -e "console.log(require('playwright/package.json').version)" 2>/dev/null || true)"
  pip install -q "playwright${V:+==$V}" 2>/dev/null || pip install -q --break-system-packages "playwright${V:+==$V}"
fi
python3 -c "import playwright, PIL, jinja2" && echo "kit ready: $(ls "$KIT/fonts" | wc -l) fonts, $(ls "$KIT/assets" | wc -l) assets"
