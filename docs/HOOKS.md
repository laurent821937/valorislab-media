# Bibliothèque de hooks VALORISLAB (charte v8, demande de Laurent du 05/12/2026)

But : arrêter le pouce en moins d'une seconde, puis donner une raison de swiper jusqu'à la slide 6 (le déclic).
Sources de méthode (recherche du 05/12/2026, mécanismes seulement, jamais leurs textes) : guide « The Anatomy of a Great Hook » de Buffer (buffer.com/resources/good-hooks), « 15 Best Carousel Hooks » (imagine.art), « 30 Hook Formulas » et formats de carrousels qui génèrent des enregistrements (dev.to), « 25 Finance Carousel Post Ideas » (upgrow.com). Ces guides sont des conseils de praticiens, pas des mesures : on garde ce qui marche **chez nous** (rapport `perf-*.md`).

## Les 7 règles d'un hook VALORISLAB
1. **Un sujet technique Bourse ou Crypto, accroché par une situation ou un chiffre réel** (« 1 000 $ en Bitcoin. *Un an plus tard : 233 $.* », « Tu cliques sur « Acheter ». *À quel prix ?* »). La tension humaine reste le moteur : la peur, la gêne, la comparaison, la fatigue, la culpabilité, le soulagement. Le mot technique n'arrive jamais en couverture.
2. **12 mots au maximum**, en deux temps : la phrase en vert profond pose la scène, la partie en bronze (`*…*`) crée le choc ou le contre-pied.
3. **Le test « c'est moi »** : un Belge de 20 à 45 ans se reconnaît en une seconde.
4. **Une promesse tenue** : la réponse arrive en slide 6 (le déclic), jamais avant, jamais dans la légende.
5. **Zéro clickbait mensonger**, zéro promesse de gain, zéro chiffre non sourcé (exemple fictif signalé).
6. **Un style différent par contenu dans la semaine** (`hook_style`, contrôlé par `kit/text_check.py`), 5 variantes dans `hook_variants` couvrant au moins 3 styles.
7. **Le sous-titre relance** : une question ou une promesse qui ouvre une boucle (« Et si ton blocage venait d'une question que personne ne t'a posée ? »).

## Les 18 styles (valeurs de `hook_style`)

| Style | Mécanisme | Formule | Exemple adapté à la niche |
|---|---|---|---|
| `contre-pied` | Prendre l'idée reçue à rebours | « Pas X. *Y.* » / « Tu crois que X. *C'est Y.* » | « Pas peur de la Bourse. *Peur de mal faire.* » |
| `verite-cachee` | Ce que personne ne dit | « Personne ne te dit que *…* » | « Personne ne te dit que *ta banque gagne sur ton compte à vue.* » |
| `miroir` | Question où l'on se reconnaît | « Toi aussi, *…* ? » | « Tu offres pour faire plaisir. *Ou pour ne pas décevoir ?* » |
| `scene` | Un moment précis de la vie | « Vendredi, 23 h. *…* » | « Dimanche soir. *Tu n'oses pas ouvrir ton appli bancaire.* » |
| `comparaison` | Deux vies, une différence | « Même salaire. *Deux fins de mois.* » | « Ils achètent une maison. *Toi, tu regardes ton compte.* » |
| `chiffre-choc` | Un chiffre concret et vérifié | « [Chiffre]. *Pour [petite chose].* » | « 31 € par mois. *Pour 3 applis oubliées.* » |
| `consequence` | Le coût caché d'une habitude | « Ce que [habitude] *te coûte vraiment.* » | « Ce que ton « je verrai plus tard » *te coûte vraiment.* » |
| `mythe` | Phrase entendue partout, jugée | « « … » *Vrai ?* » | « « Il faut beaucoup d'argent pour investir. » *Vrai ?* » |
| `erreur-commune` | L'erreur que presque tout le monde fait | « L'erreur que *90 % des débutants…* » (seulement si sourcé, sinon « que beaucoup font ») | « L'erreur que beaucoup font *avec leur première prime.* » |
| `confession` | Aveu du protagoniste, vulnérabilité | « J'ai fait X. *Voilà ce que ça m'a appris.* » | « J'ai attendu 3 ans pour investir. *Mauvaise idée.* » |
| `identite` | Ciblage par situation | « Si tu as 30 ans et *…* » | « Si tu as 30 ans et *pas encore d'épargne de côté…* » |
| `pov` | Point de vue, on vit la scène | « POV : *…* » | « POV : *ton salaire tombe et il est déjà parti.* » |
| `histoire` | Début d'histoire, suite au swipe | « [Événement]. *Puis [retournement].* » | « Tu t'es fait arnaquer. *Et on te rappelle.* » |
| `question-choc` | Question qui dérange | « Et si *…* ? » | « Et si ton épargne *te rendait plus pauvre ?* » (avec source) |
| `urgence` | Moment du calendrier | « Avant le [date], *…* » | « Avant le 31 décembre, *vérifie ce chiffre.* » |
| `autorite` | Fait officiel (FSMA, SPF, BNB) | « La FSMA *ne t'appellera jamais pour ça.* » | « La FSMA a listé *51 nouvelles fausses plateformes.* » (date et source) |
| `permission` | Déculpabiliser, libérer | « Tu as le droit de *…* » | « Tu as le droit de dire non *au resto de trop.* » |
| `liste` | Liste avec tension | « 3 signes que *…* » | « 3 signes que *ton budget te ment.* » |

Les anciens styles v7 (`defi`, `avant-apres`, `moment`, `message`, `contre-intuitif`, `personnage`, `episode`, `objet`) restent acceptés.

## Structure de rétention (arc v8.1 en 7 slides, douleur puis solution)
1. **La douleur** (couverture) : une phrase où l'on se reconnaît + sous-titre qui ouvre la boucle.
2. **La scène** : le moment vécu, avec les mots du lecteur.
3. **Le coût caché** : ce que ça coûte vraiment (stress, argent, années, relations), chiffre sourcé ou exemple fictif signalé.
4. **Le contre-pied** : ce n'est pas ta faute, la vraie cause est ailleurs.
5. **Le premier pas** : 3 gestes maximum, faisables aujourd'hui.
6. **Le déclic et la suite** : la phrase qui change le regard + « ce n'est que le début : il existe un plan » (révélation, jamais dans la légende).
7. **La conclusion** : une phrase forte + « C'est l'étape X du kit Mon Plan Valoris » + bouton « Kit gratuit : lien dans ma bio ».

## Légende
Ligne 1 : le mot-clé + la tension (jamais la réponse). Ligne 2 : la promesse (« Le déclic est en slide 6. »). Ligne 3 : une seule question personnelle. Puis la source, la mention, 3 à 5 hashtags dont #belgique, et « Kit gratuit : lien dans ma bio. ».
