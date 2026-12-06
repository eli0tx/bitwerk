"""Wi-Fi de la barre LED, par NetworkManager (nmcli).

- Réseaux enregistrés : la barre se connecte toute seule au premier qui est à portée.
- Mode configuration : si aucun réseau connu n'est joignable au bout de DELAI_SANS_WIFI
  secondes, la barre crée son propre réseau ouvert « BarreLED-XXXX » (point d'accès +
  portail captif : la page de réglage s'ouvre toute seule sur le téléphone). Toutes les
  ESSAI_RETOUR secondes, si aucun téléphone n'y est connecté, elle réessaie les réseaux connus
  (utile après une coupure de courant : la box redémarre plus lentement que la barre).
- Ajout / oubli de réseaux et passage manuel en mode configuration depuis la page web.

Nécessite : NetworkManager (par défaut sur Raspberry Pi OS), dnsmasq-base et iw.
"""
import os
import re
import socket
import subprocess
import threading
import time

INTERFACE = os.environ.get("BARRE_WIFI_IF", "wlan0")
PROFIL_AP = "barre-config"
ADRESSE_AP = "10.42.0.1"
PREFIXE = "wifi-"
DELAI_SANS_WIFI = int(os.environ.get("BARRE_WIFI_DELAI", 60))
ESSAI_RETOUR = int(os.environ.get("BARRE_WIFI_RETOUR", 180))
FICHIER_DNS = "/etc/NetworkManager/dnsmasq-shared.d/barre-portail.conf"

verrou_operation = threading.Lock()      # une seule opération réseau à la fois
_cache_scan = []
_annoncer = lambda texte, couleur="#ffffff", duree=None: None   # remplacé par barre.py
en_config = False                        # lu par le serveur web (portail captif)


# ---------------------------------------------------------------- outils
def nmcli(*args, attente=40):
    try:
        r = subprocess.run(["nmcli", *args], capture_output=True, text=True, timeout=attente)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.TimeoutExpired) as ex:
        return 1, "", str(ex)


def champs(ligne):
    """Découpe une ligne `nmcli -t` (les « : » des valeurs sont échappés en « \\: »)."""
    morceaux = re.split(r"(?<!\\):", ligne)
    return [m.replace("\\:", ":").replace("\\\\", "\\") for m in morceaux]


def nom_ap():
    try:
        with open(f"/sys/class/net/{INTERFACE}/address") as f:
            mac = f.read().strip().replace(":", "")
        return "BarreLED-" + mac[-4:].upper()
    except OSError:
        return "BarreLED"


def nom_hote():
    return socket.gethostname().lower()


def adresse_ip():
    try:
        r = subprocess.run(["ip", "-4", "-o", "addr", "show", INTERFACE],
                           capture_output=True, text=True, timeout=5)
        m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", r.stdout)
        return m.group(1) if m else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


# ---------------------------------------------------------------- état
def etat():
    """{'mode': 'client'|'config'|'deconnecte', 'ssid', 'ip', 'nom_ap', 'hote'}"""
    mode, ssid = "deconnecte", ""
    _, sortie, _ = nmcli("-t", "-f", "DEVICE,STATE,CONNECTION", "device")
    for ligne in sortie.splitlines():
        c = champs(ligne)
        if len(c) >= 3 and c[0] == INTERFACE:
            if c[2] == PROFIL_AP:
                mode = "config"
            elif c[1].startswith("connected"):
                mode = "client"
    if mode == "client":
        _, sortie, _ = nmcli("-t", "-f", "ACTIVE,SSID", "device", "wifi", "list", "--rescan", "no")
        for ligne in sortie.splitlines():
            c = champs(ligne)
            if len(c) >= 2 and c[0] == "yes":
                ssid = c[1]
    return {"mode": mode, "ssid": ssid, "ip": adresse_ip() if mode != "deconnecte" else "",
            "nom_ap": nom_ap(), "hote": nom_hote(), "adresse_ap": ADRESSE_AP}


def reseaux_enregistres():
    reseaux = []
    _, sortie, _ = nmcli("-t", "-f", "NAME,TYPE", "connection", "show")
    for ligne in sortie.splitlines():
        c = champs(ligne)
        if len(c) >= 2 and c[1] == "802-11-wireless" and c[0] != PROFIL_AP:
            _, s, _ = nmcli("-g", "802-11-wireless.ssid", "connection", "show", c[0])
            reseaux.append({"profil": c[0], "ssid": s.strip() or c[0]})
    return reseaux


def scanner():
    """Réseaux à portée, du plus fort au plus faible. En mode configuration, la radio sert
    de point d'accès : on renvoie la liste relevée juste avant de l'ouvrir."""
    global _cache_scan
    if en_config:
        return _cache_scan
    _, sortie, _ = nmcli("-t", "-f", "SSID,SIGNAL,SECURITY", "device", "wifi", "list",
                         "--rescan", "yes", attente=30)
    vus = {}
    for ligne in sortie.splitlines():
        c = champs(ligne)
        if len(c) < 3 or not c[0]:
            continue
        signal = int(c[1]) if c[1].isdigit() else 0
        if c[0] not in vus or signal > vus[c[0]]["signal"]:
            vus[c[0]] = {"ssid": c[0], "signal": signal, "securise": c[2] not in ("", "--")}
    _cache_scan = sorted(vus.values(), key=lambda r: -r["signal"])
    return _cache_scan


def clients_ap():
    try:
        r = subprocess.run(["iw", "dev", INTERFACE, "station", "dump"],
                           capture_output=True, text=True, timeout=5)
        return r.stdout.count("Station ")
    except (OSError, subprocess.TimeoutExpired):
        return 0


# ---------------------------------------------------------------- actions
def valider(ssid, mdp):
    if not ssid or len(ssid.encode()) > 32:
        raise ValueError("nom de réseau invalide")
    if mdp and not 8 <= len(mdp) <= 63:
        raise ValueError("le mot de passe Wi-Fi doit faire de 8 à 63 caractères")


def enregistrer(ssid, mdp):
    """Crée (ou remplace) le profil du réseau ; il sera prioritaire sur les autres."""
    valider(ssid, mdp)
    for r in reseaux_enregistres():
        if r["ssid"] == ssid:
            nmcli("connection", "delete", r["profil"])
    profil = PREFIXE + ssid
    args = ["connection", "add", "type", "wifi", "ifname", INTERFACE, "con-name", profil,
            "ssid", ssid, "connection.autoconnect", "yes",
            "connection.autoconnect-priority", "10", "802-11-wireless.powersave", "2"]
    if mdp:
        args += ["wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", mdp]
    code, _, err = nmcli(*args)
    if code != 0:
        raise RuntimeError(err.strip() or "échec de l'enregistrement")
    return profil


def oublier(profil):
    if profil == PROFIL_AP:
        raise ValueError("profil réservé")
    code, _, err = nmcli("connection", "delete", profil)
    if code != 0:
        raise RuntimeError(err.strip() or "profil introuvable")


def _preparer_portail():
    """Redirige toutes les requêtes DNS des téléphones connectés vers la barre."""
    try:
        os.makedirs(os.path.dirname(FICHIER_DNS), exist_ok=True)
        contenu = f"address=/#/{ADRESSE_AP}\n"
        if not os.path.isfile(FICHIER_DNS) or open(FICHIER_DNS).read() != contenu:
            with open(FICHIER_DNS, "w") as f:
                f.write(contenu)
    except OSError:
        pass


def annonce_config():
    _annoncer(f"Wi-Fi à configurer : connecte-toi au réseau {nom_ap()} puis ouvre http://{ADRESSE_AP}",
              "#ff9f0a", None)


def demarrer_config():
    """Ouvre le point d'accès « BarreLED-XXXX » (ouvert, sans mot de passe)."""
    global en_config
    scanner()                                   # liste des réseaux, relevée avant de couper la radio
    _preparer_portail()
    nmcli("connection", "delete", PROFIL_AP)
    code, _, err = nmcli("connection", "add", "type", "wifi", "ifname", INTERFACE,
                         "con-name", PROFIL_AP, "autoconnect", "no", "ssid", nom_ap(),
                         "802-11-wireless.mode", "ap", "802-11-wireless.band", "bg",
                         "ipv4.method", "shared", "ipv4.addresses", f"{ADRESSE_AP}/24",
                         "ipv6.method", "disabled")
    if code == 0:
        code, _, err = nmcli("connection", "up", PROFIL_AP)
    if code == 0:
        en_config = True
        annonce_config()
        return True
    _annoncer("Wi-Fi : impossible d'ouvrir le mode configuration (dnsmasq-base installé ?)", "#ff3c28", 30)
    print("mode configuration :", err.strip(), flush=True)
    return False


def arreter_config():
    global en_config
    nmcli("connection", "down", PROFIL_AP)
    en_config = False


def reconnecter_connus(attente=40):
    """Laisse NetworkManager choisir le meilleur réseau enregistré à portée."""
    nmcli("device", "set", INTERFACE, "autoconnect", "yes")
    code, _, _ = nmcli("--wait", str(attente), "device", "connect", INTERFACE, attente=attente + 5)
    return code == 0 and etat()["mode"] == "client"


def annonce_connecte(duree=45):
    e = etat()
    if e["mode"] == "client":
        _annoncer(f"Connecté à {e['ssid']} : http://{e['hote']}.local  ou  http://{e['ip']}", "#30d158", duree)


def changer_reseau(ssid, mdp, maintenant=True):
    """Enregistre un réseau et, si demandé, bascule dessus (à lancer dans un thread)."""
    with verrou_operation:
        profil = enregistrer(ssid, mdp)
        if not maintenant:
            return
        etait_config = en_config
        _annoncer(f"Connexion à {ssid}…", "#0a84ff", None)
        time.sleep(1.5)                         # laisse la page recevoir sa réponse
        if etait_config:
            arreter_config()
            time.sleep(2)
        code, _, err = nmcli("--wait", "40", "connection", "up", profil, attente=50)
        if code == 0:
            annonce_connecte()
            return
        print("connexion échouée :", err.strip(), flush=True)
        nmcli("connection", "delete", profil)   # mauvais mot de passe le plus souvent
        if not etait_config and reconnecter_connus():
            _annoncer(f"Échec de connexion à {ssid} (mot de passe ?) — retour au réseau précédent", "#ff3c28", 20)
            return
        demarrer_config()
        _annoncer(f"Échec de connexion à {ssid} (mot de passe ?) — réessaie", "#ff3c28", 20)


def passer_en_config():
    with verrou_operation:
        demarrer_config()


# ---------------------------------------------------------------- surveillance
def boucle(annoncer):
    """Thread de surveillance : ouvre / referme le mode configuration selon les besoins."""
    global _annoncer, en_config
    _annoncer = annoncer
    debut_sans_wifi = time.monotonic()
    debut_config = None
    premiere_annonce = True
    while True:
        time.sleep(5)
        if not verrou_operation.acquire(blocking=False):
            continue
        try:
            e = etat()
            maintenant = time.monotonic()
            if e["mode"] == "client":
                if en_config or premiere_annonce:
                    annonce_connecte(30)
                en_config, debut_config, premiere_annonce = False, None, False
                debut_sans_wifi = None
            elif e["mode"] == "config":
                if not en_config:               # point d'accès hérité d'un redémarrage du programme
                    if clients_ap() == 0 and not _cache_scan:
                        arreter_config()        # on le rouvre pour relever la liste des réseaux
                        demarrer_config()
                    en_config = True
                    annonce_config()
                debut_config = debut_config or maintenant
                if (maintenant - debut_config > ESSAI_RETOUR and clients_ap() == 0
                        and reseaux_enregistres()):
                    arreter_config()
                    if reconnecter_connus():
                        annonce_connecte()
                        debut_config = None
                    else:
                        demarrer_config()
                        debut_config = time.monotonic()
            else:
                debut_sans_wifi = debut_sans_wifi or maintenant
                if maintenant - debut_sans_wifi > DELAI_SANS_WIFI:
                    if demarrer_config():
                        debut_config = time.monotonic()
                    premiere_annonce = False
                    debut_sans_wifi = None
        except Exception as ex:                 # noqa: BLE001 — ne jamais tuer la surveillance
            print("surveillance Wi-Fi :", ex, flush=True)
        finally:
            verrou_operation.release()
