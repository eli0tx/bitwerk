# Barre LED — logiciel

Programme unique (`barre.py`) qui pilote les panneaux et sert une télécommande web
(`page.html`) pour l'iPhone, en deux onglets :

- **Texte** : défilant / fixe / horloge, texte, couleur, vitesse, choix parmi toutes
  les polices BDF de la bibliothèque (6 à 24 px) ;
- **Médias** : photos, GIF animés et vidéos téléversés depuis l'iPhone (500 Mo max,
  vidéos coupées à 5 min), convertis une fois au format de la barre (cadrage remplir /
  ajuster / étirer) puis rejoués en boucle. Les médias sont reconvertis automatiquement
  si la taille de la barre change (passage de 2 à 4 panneaux).

Luminosité et marche/arrêt communs aux deux onglets. Réglages gardés dans `etat.json`,
médias dans `medias/` : tout est retrouvé au redémarrage.

## Installation sur le Pi

```bash
# 1. Liaison Python de la bibliothèque (une fois ; 10–20 min sur un Zero 2 W)
#    Depuis février 2026 la bibliothèque s'installe avec pip (plus de make build-python).
sudo apt install -y python3-dev cython3 python3-pip cmake ninja-build python3-pil
cd ~/rpi-rgb-led-matrix
sudo pip3 install . --break-system-packages
cd ~ && sudo python3 -c "import rgbmatrix; print('OK')"

# 1 bis. ffmpeg (GIF et vidéos), dnsmasq-base et iw (mode configuration Wi-Fi)
sudo apt install -y ffmpeg dnsmasq-base iw

# 2. Copier ce dossier sur le Pi (depuis le Mac) :
#    scp -r logiciel UTILISATEUR@NOM_DU_PI.local:~/barre-led

# 3. Essai
sudo python3 ~/barre-led/barre.py
#    iPhone : http://NOM_DU_PI.local (ou l'adresse Tailscale) → Partager → Sur l'écran d'accueil

# 4. Démarrage automatique
sed -i "s/UTILISATEUR/$USER/" ~/barre-led/barre-led.service
sudo cp ~/barre-led/barre-led.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now barre-led
```

Passer à 4 panneaux : `Environment=BARRE_CHAINE=4` dans le service, puis
`sudo systemctl daemon-reload && sudo systemctl restart barre-led`.

## Scintillement

Réglages par variables d'environnement dans le service (`sudo systemctl edit --full barre-led`) :

| Variable | Défaut | Effet |
|---|---|---|
| `BARRE_PWM_BITS` | 11 | 7–8 : rafraîchissement 3 à 8× plus rapide (un peu moins de nuances) |
| `BARRE_LIMITE_HZ` | 0 | plafonne la fréquence (ex. 200) : rafraîchissement régulier |
| `BARRE_RALENTI` | 2 | 3–4 si pixels parasites, 1 si l'image reste propre (plus rapide) |
| `BARRE_PWM_LSB_NS` | 130 | 100 : un peu plus rapide ; plus haut si couleurs sombres bruitées |
| `BARRE_PWM_DITHER` | 0 | 1–2 : plus rapide, nuances par tramage |
| `BARRE_AFFICHE_HZ` | 0 | 1 : écrit la fréquence mesurée dans le journal |

Vérifier aussi : `cat /proc/cmdline` doit contenir `isolcpus=3`, et `vcgencmd get_throttled` doit donner `0x0`.

## Wi-Fi (configuration depuis un téléphone)

`wifi.py` (importé par `barre.py`) gère le Wi-Fi par NetworkManager :

- **Mode configuration** : si aucun Wi-Fi connu n'est joignable 60 s après le démarrage, la barre
  crée son propre réseau ouvert **« BarreLED-XXXX »** et le fait défiler sur les panneaux. On s'y
  connecte avec un téléphone : la page s'ouvre toute seule (portail captif), sinon ouvrir
  `http://10.42.0.1`. On choisit son Wi-Fi, on tape le mot de passe, la barre s'y connecte et
  affiche sa nouvelle adresse. Mauvais mot de passe → message d'erreur et retour au mode configuration.
- Toutes les 3 min, si personne n'est connecté au réseau de configuration, la barre réessaie les
  réseaux connus (box qui redémarre après une coupure de courant).
- **Onglet Wi-Fi** de la télécommande : réseau actuel, recherche, connexion, enregistrement d'un
  réseau pas à portée (« Se connecter maintenant » décoché), oubli d'un réseau, passage manuel en
  mode configuration.

Variables : `BARRE_WIFI=0` (désactive), `BARRE_WIFI_DELAI` (60 s), `BARRE_WIFI_RETOUR` (180 s),
`BARRE_WIFI_IF` (wlan0). Le Wi-Fi du Pi Zero 2 W est en 2,4 GHz uniquement.

## Panneaux différents (image découpée, décalée, à moitié allumée)

| Variable | Défaut | Quand l'utiliser |
|---|---|---|
| `BARRE_CHAINE` | 2 | nombre de panneaux à la suite (4 pour la barre complète) |
| `BARRE_PARALLELE` | 1 | 2 ou 3 si des panneaux sont branchés sur Port 2 / Port 3 de la carte |
| `BARRE_MULTIPLEXAGE` | 0 | panneaux 1/8 scan ou « outdoor » : essayer 1 à 18 |
| `BARRE_ADRESSAGE` | 0 | lignes mélangées : essayer 1 à 5 |
| `BARRE_BALAYAGE` | 0 | 1 = entrelacé |
| `BARRE_RANGEES` / `BARRE_COLONNES` | 32 / 64 | taille d'un panneau |
| `BARRE_RVB` | RGB | couleurs inversées : RBG, BGR, GRB… |
| `BARRE_MAPPER` | — | rotation / disposition : `Rotate:180`, `U-mapper`… |

Trouver les bons réglages avec la démo (barre arrêtée : `sudo systemctl stop barre-led`) :
`sudo ~/rpi-rgb-led-matrix/examples-api-use/demo -D0 --led-rows=32 --led-cols=64 --led-chain=4 --led-gpio-mapping=regular --led-multiplexing=1`
puis reporter la valeur dans le service.
