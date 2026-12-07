# Contexte à donner à un assistant IA (ChatGPT, Claude…) pour modifier la barre LED

> Copier tout ce document au début de la conversation, puis décrire la modification voulue.

---

Tu vas m'aider à modifier le programme d'une **barre lumineuse à panneaux LED** pilotée par un
Raspberry Pi. Voici tout le contexte. Lis-le en entier avant de proposer quoi que ce soit.

## Règles de travail (à respecter)

1. Je ne suis pas développeur : donne-moi des **commandes complètes à copier-coller**, une étape à la fois,
   et dis-moi ce que je dois voir s'afficher. Demande-moi le résultat avant de passer à la suite.
2. **Toujours faire une sauvegarde** d'un fichier avant de le modifier :
   `cp ~/barre-led/barre.py ~/barre-led/barre.py.bak-$(date +%F-%H%M)` (idem pour `page.html`, `wifi.py`).
3. Pour modifier un fichier, préfère me donner **le fichier complet** (ou la fonction complète à remplacer,
   avec ses lignes repères exactes) plutôt que des bouts isolés. Les fichiers sont en **Python 3.13** et en
   **HTML/CSS/JavaScript sans framework**, commentés en français : garde ce style.
4. **Pas de nouvelle dépendance** (pas de Flask, pas de npm, pas de framework JS) : le serveur web est la
   bibliothèque standard `http.server`, la page est un seul fichier `page.html`. Si un paquet est vraiment
   indispensable : `sudo apt install python3-xxx` (pas `pip`, sauf exception justifiée avec
   `--break-system-packages`).
5. Après chaque modification : vérifier la syntaxe (`python3 -m py_compile ~/barre-led/barre.py`),
   redémarrer (`sudo systemctl restart barre-led`), regarder le journal (`journalctl -u barre-led -n 40`).
6. Ne jamais toucher à : la configuration Wi-Fi du système, `/boot/firmware/config.txt`,
   `/boot/firmware/cmdline.txt`, la bibliothèque `~/rpi-rgb-led-matrix` — sauf si je le demande explicitement.
7. Ne jamais me demander mon mot de passe dans la conversation.

## Matériel

| Élément | Détail |
|---|---|
| Panneaux | 4 × HUB75 P5, **64 × 32 px** chacun (320 × 160 mm), réf. `YS-P5-320X160-16S` (balayage 1/16) |
| Disposition | en ligne droite → barre de **256 × 32 px** |
| Ordinateur | **Raspberry Pi Zero 2 W** (4 cœurs, 512 Mo de RAM), Raspberry Pi OS Lite 64 bits (Debian 13 « trixie ») |
| Carte d'interface | **Adafruit Triple Output HUB75 Active3 Bonnet** (3 ports) → `hardware_mapping = "regular"` |
| Câblage | Port 1 : **vide**. **Port 2** : 2 panneaux à l'endroit. **Port 3** : 2 panneaux **à l'envers** (tournés de 180°) |
| Alimentation | Mean Well LRS-200-5 (5 V 40 A) pour les panneaux ; le Pi est alimenté à part (micro-USB) |
| Réseau | Wi-Fi 2,4 GHz uniquement, géré par NetworkManager (`nmcli`) |

Accès : `ssh jojobar@192.168.1.24` (nom d'hôte `jojobar`, utilisateur `jojobar`).
La télécommande est la page **http://192.168.1.24** (port 80).

## Bibliothèque d'affichage

- **hzeller/rpi-rgb-led-matrix**, clonée dans `~/rpi-rgb-led-matrix`, module Python installé en root
  (`import rgbmatrix`, classes `RGBMatrix`, `RGBMatrixOptions`, module `rgbmatrix.graphics` avec `Font`,
  `Color`, `DrawText`, `DrawLine`, `DrawCircle`). Polices **BDF** dans `~/rpi-rgb-led-matrix/fonts/`
  (ex. `9x18B.bdf`, `10x20.bdf`, `texgyre-27.bdf`, `6x13B.bdf`…).
- Le programme doit tourner **en root** (accès matériel) ; `drop_privileges = False`.
- Images : `canvas.SetImage(image_PIL_RGB)` (Pillow). Double tampon : `toile = matrice.SwapOnVSync(toile)`.
- Le son du Pi est désactivé (conflit matériel) et le cœur 3 est réservé à l'affichage (`isolcpus=3`).
- Disposition des panneaux réglée par le **pixel mapper « Remap »** (voir variables ci-dessous) : le
  programme dessine sur une toile logique de **256 × 32** et la bibliothèque répartit sur les ports 2 et 3
  en retournant les panneaux à l'envers. **Ne pas dessiner « à l'envers » dans le code** : c'est déjà géré.
- Démo de diagnostic (barre arrêtée avant : `sudo systemctl stop barre-led`) :
  `~/rpi-rgb-led-matrix/examples-api-use/demo` et `scrolling-text-example`.

## Fichiers du programme : `~/barre-led/`

| Fichier | Rôle |
|---|---|
| `barre.py` | programme principal : affichage + serveur web + médias (≈ 650 lignes) |
| `wifi.py` | gestion du Wi-Fi par `nmcli` (mode configuration, portail captif) |
| `page.html` | télécommande web (HTML + CSS + JS dans un seul fichier, chargé au démarrage du programme) |
| `etat.json` | réglages courants (créé automatiquement) |
| `medias/<id>/` | médias téléversés : `original.*`, `images.rgb` (images brutes converties), `apercu.png`, `meta.json` |

Service systemd : `/etc/systemd/system/barre-led.service`
(`ExecStart=/usr/bin/python3 /home/jojobar/barre-led/barre.py`, `User=root`, `Restart=always`).
Réglages par variables d'environnement dans ce fichier (`sudo systemctl edit --full barre-led`, puis
`sudo systemctl daemon-reload && sudo systemctl restart barre-led`) :

```
Environment=BARRE_CHAINE=2          # panneaux par port
Environment=BARRE_PARALLELE=3       # ports utilisés (1 à 3)
Environment=BARRE_MAPPER=Remap:256,32|0,0x|0,0x|64,0n|0,0n|128,0s|192,0s
```

Autres variables reconnues : `BARRE_RALENTI` (gpio_slowdown, défaut 2), `BARRE_PWM_BITS` (11),
`BARRE_LIMITE_HZ` (0), `BARRE_PWM_LSB_NS` (130), `BARRE_PWM_DITHER` (0), `BARRE_AFFICHE_HZ` (0/1),
`BARRE_PORT` (80 ; si autre, écoute aussi sur 80), `BARRE_WIFI` (1 ; 0 = pas de gestion Wi-Fi),
`BARRE_WIFI_DELAI` (60 s), `BARRE_WIFI_RETOUR` (180 s).

## Fonctionnement de `barre.py`

Trois fils d'exécution (threads) + le serveur web :

1. **`boucle_affichage()`** : crée la matrice (`RGBMatrixOptions` remplies depuis les variables), puis en
   boucle : lit l'état partagé, dessine, `SwapOnVSync`. Ordre de priorité :
   - `annonce` (message système Wi-Fi, défilant, même barre éteinte) ;
   - sinon, si `allume` : mode `media` (lecture d'un média converti via la classe `Lecteur`), ou texte
     (`defilant`, `fixe`, `horloge`) avec la police et la couleur choisies ;
   - centrage vertical d'un texte : `y = (32 - hauteur) // 2 + ascent` (infos lues dans l'en-tête BDF,
     dictionnaire `POLICES`).
2. **`boucle_conversion()`** : convertit chaque média téléversé (Pillow pour les images fixes, `ffmpeg`
   pour GIF/vidéos à 25 i/s) en images brutes RGB à la taille de la toile (`taille_toile`).
3. **`wifi.boucle(annoncer)`** (dans `wifi.py`) : si aucun Wi-Fi connu au bout de 60 s, crée le réseau
   ouvert `BarreLED-XXXX` (point d'accès 10.42.0.1 + portail captif) ; le serveur redirige alors toute
   adresse inconnue vers la page.
4. **Serveur web** `ThreadingHTTPServer` (classe `Requete`).

**État partagé** (protégé par `verrou`, sauvegardé dans `etat.json`) :

```json
{"allume": true, "mode": "defilant", "texte": "Bonjour", "couleur": "#ff3c28",
 "vitesse": 40, "luminosite": 50, "police": "9x18B.bdf", "media": ""}
```

- `MODES = ("defilant", "fixe", "horloge", "media")`, `ETAT_DEFAUT`, et **`valider(e)`** qui nettoie chaque
  champ. **Ajouter un champ = l'ajouter à `ETAT_DEFAUT` ET à `valider()`**, sinon il est ignoré.
- Incrémenter `version` quand un changement doit relancer le défilement / le média (fait dans
  `_changer_etat` pour `texte`, `mode`, `police`, `allume`, `media`).
- `annoncer(texte, couleur, duree)` affiche un message prioritaire (durée en s, `None` = permanent).

**API HTTP** (JSON) :

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | `/` | la page `page.html` |
| GET | `/api/etat` | état courant |
| POST | `/api/etat` | modifie l'état (n'envoyer que les champs changés) → renvoie l'état complet |
| GET | `/api/polices` | `[{id, nom}]` des polices disponibles |
| GET | `/api/medias` | liste des médias (`id, nom, statut, n, fps, cadrage, erreur…`) |
| POST | `/api/medias?nom=…&cadrage=remplir\|ajuster\|etirer` | téléversement (corps = fichier brut) |
| DELETE | `/api/medias/<id>` | supprime un média |
| GET | `/medias/<id>/apercu.png` | aperçu |
| GET | `/api/wifi`, `/api/wifi/scan` | état Wi-Fi, réseaux à portée |
| POST | `/api/wifi/connecter`, `/api/wifi/oublier`, `/api/wifi/config` | gestion du Wi-Fi |

## Fonctionnement de `page.html`

- Page mobile (iPhone, mode sombre), 3 onglets : **Texte**, **Médias**, **Wi-Fi** (`<section id="page-…">`),
  carte **Luminosité** commune, interrupteur marche/arrêt en haut.
- JS principal : `ouvrir(onglet)`, `afficher(etat)` (met l'interface à jour depuis l'état),
  `envoyer(changement)` (POST `/api/etat`), `envoyerPlusTard()` (pour les curseurs), `chargerMedias()`,
  `dessinerMedias()`, `chargerWifi()`, `chercherReseaux()`.
- Pour ajouter un réglage : un champ dans le HTML → un écouteur qui appelle `envoyer({champ: valeur})` →
  mise à jour dans `afficher()` → champ ajouté côté Python (`ETAT_DEFAUT` + `valider()`) → utilisé dans
  `boucle_affichage()`.
- La page est lue **au démarrage** du programme : après modification de `page.html`, redémarrer le service,
  puis recharger la page sur le téléphone (fermer et rouvrir).

## Procédure type pour une modification

1. `ssh jojobar@192.168.1.24`
2. Sauvegarde : `cp ~/barre-led/barre.py ~/barre-led/barre.py.bak-$(date +%F-%H%M)` (et/ou `page.html`)
3. Modifier : `nano ~/barre-led/barre.py` (Ctrl+O, Entrée pour enregistrer ; Ctrl+X pour quitter),
   ou depuis un Mac : `scp barre.py jojobar@192.168.1.24:~/barre-led/`
4. Vérifier : `python3 -m py_compile ~/barre-led/barre.py && echo OK`
5. Redémarrer : `sudo systemctl restart barre-led`
6. Contrôler : `sudo systemctl status barre-led` (doit être « active (running) ») et
   `journalctl -u barre-led -n 40` (erreurs Python éventuelles)
7. En cas de problème, revenir en arrière : `cp ~/barre-led/barre.py.bak-<date> ~/barre-led/barre.py`
   puis redémarrer.

Pour tester un essai à la main (voir les erreurs en direct) : `sudo systemctl stop barre-led`, puis
`sudo -E env BARRE_CHAINE=2 BARRE_PARALLELE=3 'BARRE_MAPPER=Remap:256,32|0,0x|0,0x|64,0n|0,0n|128,0s|192,0s' python3 ~/barre-led/barre.py`
(Ctrl+C pour arrêter, puis `sudo systemctl start barre-led`).

## Limites à connaître

- Pi Zero 2 W : peu de RAM et CPU modeste → éviter les calculs lourds par image ; la boucle d'affichage
  doit rester rapide (le texte défilant est redessiné à chaque image).
- La barre fait **256 × 32 pixels** : les polices de plus de 32 px de haut ne tiennent pas.
- Une coupure de courant pendant une écriture peut corrompre la carte SD : préférer `sudo poweroff`.
- Sécurité électrique : alimentation sur 230 V, ne pas toucher le bornier ; ne pas débrancher les nappes
  barre allumée.

---

**Ma demande :** (décrire ici la modification voulue)
