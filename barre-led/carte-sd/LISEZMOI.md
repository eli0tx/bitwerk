# Réinstaller la barre LED sur une carte micro-SD neuve

Tout se prépare sur le Mac, sans le Raspberry Pi. Sur le Pi, il ne reste qu'une commande.

## 1. Sur le Mac : écrire le système (Raspberry Pi Imager)

- Appareil : **Raspberry Pi Zero 2 W** — Système : **Raspberry Pi OS Lite (64-bit)** — Stockage : la carte.
- Personnalisation :
  - nom d'hôte **`pizero`** (même adresse qu'avant : `http://pizero.local`) ;
  - utilisateur **`eli0tx`** + mot de passe ;
  - **Wi-Fi** du lieu où sera la barre (2,4 GHz), pays **FR** ; fuseau Europe/Paris, clavier fr ;
  - **SSH activé** (mot de passe).
- Écrire. Si macOS dit « disque illisible » → **Ignorer** (jamais « Initialiser »).

## 2. Sur le Mac : copier le dossier `barre` sur la carte

Retirer puis remettre la carte : une partition **`bootfs`** apparaît dans le Finder.
Copier le dossier **`barre`** (contenu de `carte-sd.zip`) à la racine de `bootfs`.

Facultatif — récupérer les photos/vidéos et réglages de l'ancienne carte : depuis le Mac, l'ancien Pi
allumé, `scp -r eli0tx@pizero.local:~/barre-led/medias eli0tx@pizero.local:~/barre-led/etat.json .`
puis les mettre dans `barre/sauvegarde/` (dossier `medias` + fichier `etat.json`).

Éjecter la carte.

## 3. Sur le Pi (le jour où il est là)

1. Carte dans le Pi, alimentation branchée, attendre 3 minutes.
2. Depuis le Mac : `ssh eli0tx@pizero.local` (si l'ancien Pi s'appelait déjà ainsi, faire d'abord
   `ssh-keygen -R pizero.local` : la « clé » du Pi a changé, c'est normal).
3. Lancer :
   ```bash
   sudo bash /boot/firmware/barre/installer.sh
   ```
   30 à 60 minutes (la bibliothèque d'affichage se compile). Le Pi redémarre tout seul à la fin.
   Si la connexion SSH coupe, l'installation continue : `tail -f /var/log/barre-installation.log`
   pour suivre ; le script peut être relancé sans risque.
4. Après le redémarrage : la barre affiche « Connecté à … » puis le texte par défaut ;
   télécommande sur `http://pizero.local`.

## Ce que fait le script

Paquets (git, outils de compilation, ffmpeg, dnsmasq-base, iw…), coupure de la sortie son,
`isolcpus=3`, Wi-Fi sans mise en veille, compilation et installation de rpi-rgb-led-matrix
(module Python), copie du logiciel dans `~/barre-led`, service `barre-led` au démarrage.

## Après

- **Anti-scintillement** : les réglages trouvés précédemment (`BARRE_PWM_BITS`, `BARRE_LIMITE_HZ`…)
  sont à remettre dans le service : `sudo systemctl edit --full barre-led`, puis
  `sudo systemctl daemon-reload && sudo systemctl restart barre-led`.
- **4 panneaux** : `BARRE_CHAINE=4` dans le service.
- **Tailscale** (accès à distance) : `curl -fsSL https://tailscale.com/install.sh | sh` puis
  `sudo tailscale up` (le Pi apparaît comme un nouvel appareil : supprimer l'ancien dans la console Tailscale).
