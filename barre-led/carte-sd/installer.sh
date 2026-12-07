#!/bin/bash
# Installation complète de la barre LED sur une carte micro-SD neuve (Raspberry Pi OS Lite 64 bits).
#
# À copier, avec le dossier « logiciel », dans un dossier « barre » de la partition « bootfs »
# de la carte (visible depuis un Mac ou un PC). Puis, sur le Pi, une seule fois :
#     sudo bash /boot/firmware/barre/installer.sh
# (option : sudo BARRE_PORT=5000 bash … pour la télécommande sur le port 5000, en plus du 80)
# Durée : 30 à 60 min sur un Zero 2 W (compilation de la bibliothèque). Le Pi redémarre à la fin.
# Journal : /var/log/barre-installation.log — le script peut être relancé sans risque.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then echo "À lancer avec sudo : sudo bash $0"; exit 1; fi
exec > >(tee -a /var/log/barre-installation.log) 2>&1
echo "=== Installation de la barre LED — $(date) ==="

ICI="$(dirname "$(readlink -f "$0")")"
UTIL="${SUDO_USER:-$(getent passwd 1000 | cut -d: -f1)}"
MAISON="$(getent passwd "$UTIL" | cut -d: -f6)"
BOOT=/boot/firmware
[ -d "$BOOT" ] || BOOT=/boot
echo "Utilisateur : $UTIL ($MAISON) — partition de démarrage : $BOOT"

echo "--- 1/6 Attente du réseau"
for i in $(seq 60); do
    getent hosts deb.debian.org >/dev/null && getent hosts github.com >/dev/null && break
    sleep 5
done
getent hosts github.com >/dev/null || { echo "Pas d'accès à Internet : vérifier le Wi-Fi."; exit 1; }

echo "--- 2/6 Paquets système"
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    git build-essential python3-dev python3-pip cython3 cmake ninja-build python3-pil \
    ffmpeg dnsmasq-base iw tmux

echo "--- 3/6 Réglages du Pi pour l'affichage"
# la sortie son utilise le même circuit que l'affichage : on la coupe
echo "blacklist snd_bcm2835" > /etc/modprobe.d/blacklist-rgb-matrix.conf
sed -i 's/^dtparam=audio=on/dtparam=audio=off/' "$BOOT/config.txt"
grep -q '^dtparam=audio=off' "$BOOT/config.txt" || echo 'dtparam=audio=off' >> "$BOOT/config.txt"
# un cœur du processeur réservé à l'affichage (moins de scintillement)
grep -q 'isolcpus=3' "$BOOT/cmdline.txt" || sed -i '1 s/$/ isolcpus=3/' "$BOOT/cmdline.txt"
# Wi-Fi : pas de mise en veille (évite les décrochages)
nmcli -t -f NAME,TYPE connection show | awk -F: '$2=="802-11-wireless"{print $1}' | while read -r c; do
    nmcli connection modify "$c" 802-11-wireless.powersave 2 || true
done

echo "--- 4/6 Bibliothèque rpi-rgb-led-matrix (compilation : 20 à 40 min)"
if [ -d "$MAISON/rpi-rgb-led-matrix/.git" ]; then
    sudo -u "$UTIL" git -C "$MAISON/rpi-rgb-led-matrix" pull --ff-only || true
else
    sudo -u "$UTIL" git clone --depth 1 https://github.com/hzeller/rpi-rgb-led-matrix.git "$MAISON/rpi-rgb-led-matrix"
fi
if ! (cd / && python3 -c "import rgbmatrix" 2>/dev/null); then
    (cd "$MAISON/rpi-rgb-led-matrix" && CMAKE_BUILD_PARALLEL_LEVEL=1 pip3 install . --break-system-packages --root-user-action=ignore)
fi
(cd / && python3 -c "import rgbmatrix; print('rgbmatrix OK')")
# programmes de démonstration (diagnostic), facultatif
sudo -u "$UTIL" make -C "$MAISON/rpi-rgb-led-matrix/examples-api-use" -j2 demo scrolling-text-example \
    >/dev/null 2>&1 || echo "(démo non compilée, sans importance)"

echo "--- 5/6 Logiciel de la barre"
install -d -o "$UTIL" -g "$UTIL" "$MAISON/barre-led"
for f in barre.py page.html wifi.py README.md; do
    install -o "$UTIL" -g "$UTIL" -m 644 "$ICI/logiciel/$f" "$MAISON/barre-led/$f"
done
# médias et réglages sauvegardés, s'il y en a dans le dossier « sauvegarde »
if [ -d "$ICI/sauvegarde" ]; then
    cp -rn "$ICI/sauvegarde/." "$MAISON/barre-led/" || true
    chown -R "$UTIL:$UTIL" "$MAISON/barre-led"
fi

echo "--- 6/6 Démarrage automatique"
sed "s#/home/UTILISATEUR#$MAISON#" "$ICI/logiciel/barre-led.service" > /etc/systemd/system/barre-led.service
# port de la télécommande (facultatif) : sudo BARRE_PORT=5000 bash installer.sh
if [ -n "${BARRE_PORT:-}" ]; then
    sed -i "/^Environment=BARRE_PARALLELE/a Environment=BARRE_PORT=${BARRE_PORT}" /etc/systemd/system/barre-led.service
    echo "Télécommande sur le port $BARRE_PORT (et 80)"
fi
systemctl daemon-reload
systemctl enable barre-led

echo "=== Installation terminée — redémarrage dans 10 s ==="
echo "Ensuite : http://$(hostname).local${BARRE_PORT:+:$BARRE_PORT} depuis un téléphone sur le même Wi-Fi."
sleep 10
reboot
