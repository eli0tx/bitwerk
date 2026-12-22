# Glissières modulaires (remplacent les éclisses)

Source : `../glissiere.scad` (`-D 'piece="…"'`). STL déjà orientés pour l'impression,
**aucun support**, tout tient dans 25 × 25 cm.

![Assemblage](apercu_assemblage.png)

## Principe

- Deux rails continus, haut et bas, vissés dans les inserts M3 des panneaux (Y = ±70).
  Le tronçon de jonction (2 vis, à ±8 de la jonction) relie aussi les panneaux entre eux.
- Les chariots se **clipsent sans outil** grâce à **4 clips souples** (2 par rail, aux coins) :
  on les pose et on appuie, les crochets passent sous les rebords des rails. Un cran tous les
  10 mm les maintient en place ; on peut les faire glisser à la main. Pour décliper : tirer
  les languettes d'un côté vers le centre et soulever.
- Deux **butées rigides** au milieu de chaque chariot s'appuient contre le nez des rebords :
  ce sont elles qui portent le poids quand la barre est au mur, pas les clips.

![Clip et butée](apercu_clip.png)
- Le dessous des chariots est à **14 mm** de la face des inserts (connecteurs : 8 mm).
- Écart dos des panneaux → mur : 51 mm (alimentation + 4 mm d'air).

![Coupe d'un rail avec un chariot](apercu_coupe_rail.png)

## Quantités

| Pièce | Rôle | 2 panneaux | 4 panneaux |
|---|---|---|---|
| `rail_jonction` (200 mm) | à cheval sur chaque jonction, haut et bas | 2 | 6 |
| `rail_milieu` (120 mm) | milieu de chaque panneau, haut et bas | 4 | 8 |
| `rail_bout` (100 mm) | les 4 coins (pièce symétrique) | 4 | 4 |
| `cle` | clavette entre deux tronçons | 8 | 16 |
| `chariot_pi` | Raspberry Pi Zero 2 W clipsé | 1 | 1 |
| `chariot_alim` | Mean Well LRS-200-5 | 1 | 1 |
| `chariot_mural` | pied à trou de serrure + colonne | 2 | 2 |
| `chariot_appui` | 2 colonnes d'appui (facultatif, contre la flexion) | 0 | 1–2 |
| `chariot_mural_fin` | variante du mural, **15 mm de large** (15 cm³), pied élargi d'un côté en bas : tour à trou de serrure en haut, crochet rigide à dents en haut (porte tout le poids), **clip standard** en bas, sans butée. Pose : glisser le crochet du haut au fond de la gorge, rabattre le bas jusqu'au clic | au choix | au choix |

Les rails haut et bas sont la même pièce, tournée de 180°, bouts compris (le 2e lamage
et la 2e clavette du bout restent inutilisés). On peut se contenter des rails
de jonction et des rails de milieu des panneaux qui portent un chariot.

## Réglage des clips (v2)

Version 2 des chariots (les rails ne changent pas) : jeu latéral ramené de ±0,5 à ±0,15 mm,
crochet à 0,15 mm du fond de gorge, cran en V de 0,75 mm, bras de 3 mm au lieu de 2,5.
Le cran reste engagé d'au moins 0,45 mm même chariot décentré (v1 : pouvait ne pas toucher).

Dans `glissiere.scad`, si besoin :
- le chariot ne rentre pas entre les rails → `jeu_nez` 0,25 ou 0,3 ;
- les clips sont encore trop souples → `clip_bras_ep` 3,5 ;
- impossible de clipser → `clip_bras_ep` 2,8 ou `jeu_fond` 0,25.

## Visserie

- Rails → panneaux : **M3 × 8** (4 + 8 + 4 = 24 vis pour 4 panneaux). Tête logée dans un lamage, accessible
  par le dessus avant de poser les chariots.
- Alimentation → chariot : **4 × M4 × 6 sans rondelle**, par-dessous, dans les taraudages du dessous
  du boîtier (entraxe 150 × 50 ; jamais plus de 3 mm dans le boîtier). À visser avant de clipser le chariot.
- Mur : vis Ø 4 à tête Ø 8–9 + chevilles, tête à ~7 mm du mur ; les chariots muraux glissent
  pour s'aligner sur les vis.

## Impression

- Rails : couchés sur leur face extérieure (gorge vers le haut), comme dans le STL.
- Chariots : plateau sur le plateau d'impression.
- PETG, couche 0,28, 3 périmètres, remplissage 15 %, supports désactivés.

## Blocage des chariots par came (v3)

Le cran des clips ne suffisait pas à immobiliser les chariots. Chaque chariot (Pi, alim, mural, appui)
porte maintenant, côté rail du haut, un **pion** sur lequel s'enclipse une **came** (`levier_came.stl`,
1 par chariot) : un disque excentré de 14 mm avec une ailette.

- Chariot posé et clipsé, tourner la came d'un **demi-tour** : la pointe de l'ailette vers le rail = serré.
  Le disque pousse contre le nez du rebord du rail et coince le chariot entre les deux rails.
- Pointe vers l'intérieur = desserré (1,7 mm de jeu) : le chariot glisse.
- Trop dur à serrer → `came_serrage` 0,15 ; ne tient pas assez → 0,5 (dans `glissiere.scad`).
- Les chariots déjà imprimés n'ont pas le pion : réimprimer ceux qu'on veut bloquer.

![Came](apercu_came.png)

## Disposition 2 × 2 (2 lignes de 2 panneaux, 640 × 320 mm)

![2 × 2](apercu_2x2.png)

- **Rails extérieurs** (haut de la ligne du haut, bas de la ligne du bas) : les rails standard,
  exactement le jeu imprimé pour 2 panneaux (réutilisé tel quel).
- **Jonction horizontale** : un **rail double** (deux profils dos à dos, 31 mm de large), vissé dans les
  inserts des deux lignes (Y = +10 et −10) : il porte les chariots des deux lignes et relie les lignes entre elles.
- Les chariots sont les mêmes (même écart entre les rails d'une ligne).

| Pièce | Quantité |
|---|---|
| `rail_jonction`, `rail_milieu`, `rail_bout` | 2 / 4 / 4 (déjà imprimés pour 2 panneaux) |
| `rail_double_jonction` (200 mm) | 1 |
| `rail_double_milieu` (120 mm) | 2 |
| `rail_double_bout` (100 mm) | 2 |
| `cle` | 8 + **8** (2 par raccord du rail double) |
| Vis M3 × 8 | 12 + **12** pour le rail double |

Les rails doubles s'impriment **debout, tels quels** (base sur le plateau) : seuls les rebords font un
petit porte-à-faux de 3 mm au-dessus des gorges, qui passe sans support en PETG (ventilation 50 %).

Logiciel pour cette disposition : ligne du haut sur le **Port 1**, ligne du bas sur le **Port 2**
(panneaux tous à l'endroit) → dans le service `BARRE_CHAINE=2` et `BARRE_PARALLELE=2`, sans mapper ;
la toile fait alors 128 × 64 px (texte centré et médias convertis automatiquement à cette taille).
