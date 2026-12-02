# VALORISLAB : identité visuelle des vidéos (reels 9:16)

Transposition en vidéo de la charte carrousel v7 « moderne » (`../../../docs/STYLE-CARROUSEL.md`,
validée par Laurent le 20/11/2026). En cas de doute, la charte carrousel fait foi. Ce fichier est
copié dans chaque projet généré par `npm run reel` (`video-projects/<slug>/DESIGN.md`).

## Prompt de style

VALORISLAB est une marque d'éducation financière belge, claire, chaleureuse et directe. Les vidéos
doivent donner l'impression qu'on fait défiler un carrousel premium qui prend vie : fond ivoire
lumineux, gros titres en capitales, une étiquette en dégradé vert vers or sur le mot fort, des
objets du quotidien rendus visibles (historique, ticket, téléphone, pastilles). Pas sombre, pas
anxiogène, pas « trading bro ». L'ambiance est lumineuse, nette, rassurante.

## Couleurs

| Token | Hex | Rôle |
|---|---|---|
| `--brand-bg` | `#F7F2EC` | Fond ivoire (`bg: "light"`) |
| `--brand-bg-alt` | `#EFE5D6` | Fond champagne (`bg: "champagne"`) |
| `--brand-surface` | `#FFFFFF` | Cartes, ticket, téléphone |
| `--brand-border` | `#E4D9C8` | Bordures fines des cartes |
| `--brand-ink` | `#141414` | Titres, pastille de rubrique, texte important |
| `--brand-text-dim` | `#6B645B` | Sous-texte, notes, sources |
| `--brand-teal` | `#1E8C78` | Départ du dégradé, courbes |
| `--brand-gold` | `#C8963A` | Fin du dégradé, signal d'alerte |
| `--brand-grad` | `linear-gradient(100deg,#1E8C78,#5DA66A 50%,#C8963A)` | Mot fort, pastilles allumées, bouton, total |

Le dégradé ne sert qu'aux petites surfaces (étiquette, pastille, bouton). Jamais en plein écran.

## Typographie

- **Inter 800, CAPITALES, interlettrage −0,045 em** : titres (120 px en couverture, 88 px dans les scènes).
- **Plus Jakarta Sans 800** : étiquette du mot fort (texte blanc sur dégradé, penchée de −2°), bouton, pastille de rubrique.
- **Inter 400/700** : sous-texte 40 px gris chaud, **gras** en noir pour le passage important.
- Monospace système pour les adresses, montants et lignes de ticket.
- Minimum 20 px pour les mentions et métadonnées, 26 px pour tout le reste.

## Logo

- Fichier : `assets/logo-emblem.webp` (emblème rond), copié depuis `kit/assets/`.
- Monogramme « VALORISLAB » en capitales espacées à côté de l'emblème, en haut à gauche.
- Jamais recoloré, déformé ni animé autrement qu'en fondu.

## Zone sûre (TikTok, Reels, Shorts)

- Texte entre x 90 et x 930, y 200 et y 1600 (interface des réseaux à droite et en bas).
- En-tête (barre de progression + monogramme + mention) de y 200 à y 300.
- Contenu de y 330 à y 1560.

## Règles de mouvement

- **Entrées seulement** (`gsap.from()`), la transition gère la sortie. Dernière scène : fondu final autorisé.
- **Couverture** : titre, étiquette de format, chiffre et en-tête visibles dès la première image (miniature et rétention) ; seuls le mot fort, la bulle, l’historique et le tampon entrent en animation.
- **Courbes** : `power3.out` (texte), `back.out(1.6)` (étiquette du mot fort, pastilles, tampon), `expo.out` (cartes), `power2.inOut` (transitions).
- **Durées** : entrées 0,35 à 0,6 s ; titre mot à mot, 0,07 s par mot ; première animation à 0,15 s.
- **Étiquette du mot fort** : arrive après le titre, en `scaleX` depuis la gauche, puis reste.
- **Révélation** : le signal (bulle `flag`, carte gagnante, pastilles `on`) s'allume en dernier dans la scène.
- **Lecture** : chaque scène dure au moins le temps de lire son texte (≈ 4,2 mots par seconde + 1 s, 7 s maximum par scène).

## Transitions

| Changement | Transition | Durée | Courbe |
|---|---|---|---|
| Entre deux scènes | Balayage vers le haut (comme un swipe) : la scène entrante monte, la sortante recule et s'estompe | 0,5 s | `power2.inOut` |
| Vers la dernière scène | Zoom avant léger + fondu | 0,6 s | `power3.inOut` |
| Fin | Fondu vers le fond ivoire | 0,5 s | `power1.in` |

## Boutons

Pilule en dégradé, Plus Jakarta Sans 800, texte blanc, rond noir avec flèche à droite :
`[ la suite  (→) ]`. Sert de teaser 0,9 s avant chaque transition (« un indice », « le calcul »).

## Iconographie

Pastille de rubrique : pilule noire, pastille ronde en dégradé à gauche contenant le chiffre ou le
symbole (« 1 », « ! », « % », « ✓ »). Pas d'icônes au trait.

## À ne pas faire

1. Pas de fond sombre en pleine page, pas de dégradé linéaire plein écran.
2. Pas de couleur hors palette, pas de police hors liste.
3. Pas de `transparent` dans les dégradés : utiliser `rgba(…, 0)`.
4. Pas de `Math.random()` ni de `Date.now()`.
5. Ne jamais révéler la réponse avant l'avant-dernière scène (même règle que le carrousel).
6. Toujours garder les mentions « fictif » et « Contenu éducatif, pas un conseil financier ».
7. Ne jamais modifier le protagoniste : uniquement les images IA déjà validées dans `kit/assets/scenes/`.

## Fichiers de référence

- `assets/logo-emblem.webp` : emblème officiel
- `assets/fonts/` : Inter et Plus Jakarta Sans (copiés depuis `kit/fonts/`, installés par `bash kit/setup.sh`)
- `../../docs/STYLE-CARROUSEL.md` (racine du dépôt) : la charte d'où viennent ces règles
