# Barre LED — guide pour la connecter à un nouveau Wi-Fi

> Ce document est fait pour être donné tel quel à un assistant (Claude ou autre) qui aidera
> la personne qui a la barre chez elle à la connecter à son Wi-Fi.
> **Note pour l'assistant** : la personne n'est pas forcément technicienne. Guide-la pas à pas,
> une commande à la fois, demande-lui ce qui s'affiche avant de passer à la suite, et ne lui
> fais jamais coller de mot de passe dans la conversation s'il n'est pas nécessaire.

## 1. Ce qu'est la barre

- Barre lumineuse de panneaux LED HUB75 P5 (64 × 32 px chacun, 320 × 160 mm), alimentée en 5 V
  par une Mean Well LRS-200-5 (branchée sur le 230 V).
- Pilotée par un **Raspberry Pi Zero 2 W** (Raspberry Pi OS Lite 64 bits, Debian 13) monté au dos,
  avec une carte Adafruit Triple HUB75 Active3.
- Un programme (`barre.py`, service systemd **`barre-led`**) affiche texte, horloge, photos, GIF et
  vidéos, et sert une **télécommande web** pour téléphone.
- Le Pi se connecte en **Wi-Fi uniquement** (pas de prise réseau).

| Élément | Valeur |
|---|---|
| Nom du Pi sur le réseau | `pizero` → `pizero.local` |
| Utilisateur SSH | `eli0tx` (mot de passe : à demander au propriétaire) |
| Télécommande | `http://pizero.local` (même Wi-Fi), ou `http://<adresse IP du Pi>` |
| Gestion du Wi-Fi | NetworkManager (`nmcli`) |
| Programme | `~/barre-led/barre.py`, service `barre-led` |

**Important : le Wi-Fi du Pi Zero 2 W ne capte que le 2,4 GHz.** Si la box diffuse un réseau
5 GHz seul, ou un réseau « fusionné » 2,4 + 5 GHz sous le même nom, il faut un réseau 2,4 GHz
séparé (option de la box) ou le partage de connexion d'un téléphone (voir 3.B).

## 2. Le principe

Le Pi garde en mémoire une liste de réseaux Wi-Fi et se connecte tout seul à celui qui est à
portée. Pour ajouter le Wi-Fi de la maison, il faut **une fois** accéder au Pi en ligne de
commande (SSH). Comme il ne connaît pas encore ce Wi-Fi, on passe par l'une des méthodes
ci-dessous, de la plus simple à la plus technique.

## 3. Méthodes

### 0. Depuis le téléphone, sans rien installer (méthode normale)

Si le programme de la barre est à jour (fichier `wifi.py` présent dans `~/barre-led/`) :

1. Brancher la barre et attendre environ **1 minute 30**. Ne trouvant aucun Wi-Fi connu, elle fait
   défiler en orange : « Wi-Fi à configurer : connecte-toi au réseau **BarreLED-XXXX** puis ouvre
   http://10.42.0.1 ».
2. Sur le téléphone : Réglages → Wi-Fi → choisir **BarreLED-XXXX** (réseau ouvert, sans mot de passe).
   La page de la barre s'ouvre toute seule ; sinon, ouvrir `http://10.42.0.1` dans le navigateur.
3. Onglet **Wi-Fi** : toucher le Wi-Fi de la maison dans la liste, taper son mot de passe,
   **Connecter**, confirmer.
4. La barre affiche en vert « Connecté à … : http://pizero.local ou http://192.168.x.x ».
   Remettre le téléphone sur le Wi-Fi de la maison et ouvrir cette adresse.
   En rouge « Échec … (mot de passe ?) » : la barre repasse en mode configuration, recommencer.

Si le réseau de la maison n'apparaît pas dans la liste : il est sans doute en 5 GHz (voir 1).
Les méthodes ci-dessous ne servent que si celle-ci n'est pas disponible.

### A. Le propriétaire ajoute le Wi-Fi à l'avance

Avant de donner la barre, le propriétaire, connecté en SSH chez lui, tape :

```bash
sudo nmcli connection add type wifi con-name maison-ami ssid "NOM_DU_WIFI" \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "MOT_DE_PASSE"
```

Chez l'ami, il suffit de brancher la barre : elle se connecte seule. Passer directement à 4.

### B. Partage de connexion d'un téléphone (aucun ordinateur requis à part pour le SSH)

Le Pi se connecte à un réseau qu'il connaît déjà. On fabrique ce réseau avec un téléphone :

1. Le propriétaire ajoute **avant le départ** un réseau de secours au Pi :
   ```bash
   sudo nmcli connection add type wifi con-name secours ssid "BarreLED-config" \
     wifi-sec.key-mgmt wpa-psk wifi-sec.psk "un-mot-de-passe-de-8-caracteres-min"
   ```
   et donne ce nom de réseau et ce mot de passe à l'ami.
2. Chez l'ami : sur le téléphone, créer un partage de connexion avec **exactement** ce nom et ce
   mot de passe.
   - iPhone : le nom du partage est le nom de l'iPhone (Réglages → Général → Informations → Nom) ;
     activer **« Optimiser la compatibilité »** dans Réglages → Partage de connexion (sinon 5 GHz).
   - Android : Réglages → Point d'accès, nom et mot de passe libres, bande **2,4 GHz**.
3. Allumer la barre ; attendre 1 à 2 minutes. Le Pi apparaît dans la liste des appareils connectés
   au partage.
4. Depuis un ordinateur connecté au même partage : `ssh eli0tx@pizero.local`
   (ou l'adresse IP affichée par le téléphone), puis ajouter le Wi-Fi de la maison (section 4).

### C. Écran et clavier branchés sur le Pi

Le Pi Zero a une sortie **mini-HDMI** et un port **micro-USB « USB »** (celui du milieu, pas « PWR »).
Avec un adaptateur mini-HDMI → HDMI, un adaptateur micro-USB OTG et un clavier USB :

1. Brancher écran et clavier, allumer la barre.
2. Se connecter avec l'utilisateur `eli0tx` et son mot de passe.
3. Ajouter le Wi-Fi de la maison (section 4) ; ici, `nmtui` (menu texte) est aussi pratique :
   `sudo nmtui` → « Activer une connexion » → choisir le réseau.

L'affichage LED peut continuer pendant ce temps.

### D. Dernier recours : réinstaller la carte micro-SD

Avec Raspberry Pi Imager sur un ordinateur (appareil « Raspberry Pi Zero 2 W », système
« Raspberry Pi OS Lite (64-bit) », réglages : nom d'hôte `pizero`, utilisateur, **Wi-Fi de la maison**,
SSH activé). **Cela efface tout** : il faut ensuite réinstaller la bibliothèque et le programme
(voir `barre-led/logiciel/README.md` du dépôt et `barre-led/REPRISE.md`). À éviter si possible.

## 4. Ajouter le Wi-Fi de la maison (une fois connecté en SSH ou au clavier)

```bash
# voir les réseaux à portée (le Wi-Fi de la maison doit apparaître ; sinon : problème de 2,4 GHz)
nmcli device wifi list

# se connecter et l'enregistrer (le Pi s'y reconnectera tout seul ensuite)
sudo nmcli device wifi connect "NOM_DU_WIFI" password "MOT_DE_PASSE"

# vérifier
nmcli connection show
hostname -I          # adresse IP du Pi sur ce réseau
```

Si la connexion SSH passait par le partage de connexion, elle coupe au moment où le Pi change
de réseau : c'est normal. Se reconnecter ensuite au Wi-Fi de la maison.

Commandes utiles :

```bash
nmcli connection show                                 # réseaux enregistrés
sudo nmcli connection modify "NOM" connection.autoconnect-priority 10   # réseau prioritaire
sudo nmcli connection delete "NOM"                    # oublier un réseau
sudo nmcli connection modify "NOM" wifi.powersave 2   # évite les décrochages du Wi-Fi
```

## 5. Vérifier que tout marche

1. Sur un téléphone connecté au **même Wi-Fi** que la barre, ouvrir `http://pizero.local`
   (taper `http://` devant). Si la page ne s'ouvre pas, utiliser l'adresse donnée par `hostname -I`,
   ou celle que la box attribue à « pizero ».
2. Ajouter la page à l'écran d'accueil (Safari : Partager → Sur l'écran d'accueil).
3. Si la barre n'affiche rien :
   ```bash
   sudo systemctl status barre-led       # doit être « active (running) »
   sudo systemctl restart barre-led
   journalctl -u barre-led -n 50         # dernières lignes du journal en cas d'erreur
   ```

## 6. Précautions

- **230 V** : l'alimentation est branchée sur le secteur ; ne pas toucher son bornier barre allumée.
- Ne pas brancher ou débrancher les nappes des panneaux ni la carte HUB75 quand c'est allumé.
- Éteindre proprement avant de couper le courant si possible : `sudo poweroff`, attendre 20 s.
- Ne pas mettre de mot de passe Wi-Fi ou SSH dans un fichier partagé ou un message public.

## 7. Pour aller plus loin

Le dépôt du projet (`barre-led/` sur la branche `claude/relaxed-gauss-77mu3v`) contient tout :
fichiers 3D des supports (`glissiere.scad`), logiciel (`logiciel/`), et un résumé complet du projet
(`REPRISE.md`). Réglages anti-scintillement : `logiciel/README.md`, section « Scintillement ».
