# valorislab-media

Kit de publication automatique VALORISLAB (Facebook, Instagram, TikTok via Buffer).

- `docs/STRATEGIE.md` : ligne éditoriale validée (référence de toute génération).
- `docs/STYLE-CARROUSEL.md` : charte visuelle v4 des carrousels (modèle : `kit/assets/references/carrousel-v4/`).
- `docs/RUNBOOK.md` : procédure hebdomadaire suivie par la tâche planifiée Claude.
- `kit/` : gabarits de slides (HTML → JPEG via Playwright), rendu, validation, installation des polices.
- `content/` : contenus générés (JSON : slides + légendes + sources).
- `media/` : visuels publiés. URL publique permanente (liée au commit) :
  `https://raw.githubusercontent.com/laurent821937/valorislab-media/<SHA>/media/...`
- `state/` : configuration Buffer et historique des sujets (anti-doublons).
- `reports/` : rapport de chaque exécution.
- `montage/` : Kit Montage Claude (FR), montage vidéo avec Claude Code (HyperFrames, reels, sous-titres, motion design). Source et version : `montage/UPSTREAM.txt`.
  Installation : `cd montage && npm ci --onnxruntime-node-install-cuda=skip && npm run setup`. Ouvrir Claude Code dans `montage/` pour charger ses skills (`/short-form-edit`, `/edit-video`...).
  Reel depuis un carrousel : `cd montage && npm run reel -- ../content/<semaine>/<id>.json` puis, dans `video-projects/reel-<id>/`, `npx hyperframes render --quality draft --output renders/reel.mp4`. Charte vidéo : `montage/brand/valorislab/DESIGN.md` (polices : `bash kit/setup.sh`).

Ne pas supprimer `media/` : les posts programmés pointent vers ces fichiers.
