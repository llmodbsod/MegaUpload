from __future__ import annotations
from typing import Any, Dict, Optional, Tuple, List

import yaml
from .paths import SKETCHES_ROOT


# -----------------------------
# Chargement / sauvegarde YAML
# -----------------------------
def load_sketch_config(family: str, sketch_name: str) -> Dict[str, Any]:
    """
    Charge flash.yml dans le dossier du sketch si présent.

    family: "arduino" ou "esp"
    sketch_name: nom du dossier du sketch
    """
    if family not in ("arduino", "esp"):
        return {}

    sketch_dir = SKETCHES_ROOT / family / sketch_name
    cfg_path = sketch_dir / "flash.yml"
    if not cfg_path.is_file():
        return {}

    try:
        with cfg_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        if not isinstance(data, dict):
            return {}
        return data
    except Exception as e:
        print(f"⚠️  Impossible de lire la config {cfg_path}: {e}")
        return {}


def save_sketch_config(family: str, sketch_name: str, data: Dict[str, Any]) -> None:
    """
    Écrit un flash.yml dans le dossier du sketch.
    Crée le dossier s'il n'existe pas.
    """
    if family not in ("arduino", "esp"):
        raise ValueError(f"Famille inconnue: {family}")

    sketch_dir = SKETCHES_ROOT / family / sketch_name
    sketch_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = sketch_dir / "flash.yml"

    with cfg_path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)

    print(f"✅ Configuration enregistrée dans {cfg_path}")


# -----------------------------
# Petit helper d'input
# -----------------------------
def _ask(prompt: str, default: Optional[str] = None) -> str:
    """
    Pose une question à l'utilisateur, avec une valeur par défaut optionnelle.
    Retourne toujours une chaîne (éventuellement vide).
    """
    if default is not None and default != "":
        full = f"{prompt} [{default}]: "
    else:
        full = f"{prompt}: "
    val = input(full).strip()
    if val:
        return val
    if default is not None:
        return default
    return ""


# -----------------------------
# Wizard interactif
# -----------------------------
def run_config_wizard(family: str, sketch_name: str) -> None:
    """
    Assistant interactif pour générer ou modifier un profil dans flash.yml.

    - demande le nom du profil (configuration)
    - choix du Wi-Fi (optionnel)
    - choix du nombre de cartes
    - pour chaque carte :
        * arduino: FQBN + port
        * esp serial: chip + port + baud + address
        * esp ota: chip + host + port + password
    - optionnel : configuration du cycle Bunnyhop pour ce profil
    """
    print(f"\n=== Configuration du sketch '{sketch_name}' ({family}) ===\n")

    # Charger éventuelle config existante pour garder les autres profils
    existing = load_sketch_config(family, sketch_name)
    profiles: Dict[str, Any] = existing.get("profiles", {}) or {}

    # Nom du profil
    raw_name = _ask(
        "Nom de cette configuration (profil)",
        existing.get("active_profile", "default"),
    )
    profile_name = (raw_name or "default").strip()
    if not profile_name:
        profile_name = "default"
    # On évite les espaces dans les noms de profils (plus simple en CLI)
    profile_name = profile_name.replace(" ", "_")

    print(f"\n>>> Profil sélectionné: '{profile_name}'\n")

    # Wi-Fi commun (optionnel)
    wifi: Dict[str, Any] = {}
    use_wifi = _ask("Configurer un Wi-Fi pour ce profil ? (o/n)", "o").lower()
    if use_wifi.startswith("o"):
        wifi_ssid = _ask("SSID Wi-Fi (laisser vide si inutile)", "")
        wifi_pass = _ask("Mot de passe Wi-Fi (laisser vide si inutile)", "")
        if wifi_ssid:
            wifi["ssid"] = wifi_ssid
        if wifi_pass:
            wifi["password"] = wifi_pass

    # Nombre de cartes
    nb_str = _ask("Combien de cartes veux-tu configurer pour ce profil ?", "1")
    try:
        nb = max(1, int(nb_str))
    except ValueError:
        nb = 1

    boards = []
    for i in range(1, nb + 1):
        print(f"\n--- Carte #{i} ---")

        name = _ask("Nom de cette carte (ex: arduino_1, esp_serial_1)", f"board_{i}")

        if family == "arduino":
            # Pour l'instant, on ne supporte que le flash série côté Arduino
            method = "serial"
            fqbn = _ask("FQBN (ex: arduino:avr:uno)", "arduino:avr:uno")
            port = _ask("Port série (ex: /dev/ttyACM0)", "/dev/ttyACM0")

            board = {
                "name": name,
                "family": "arduino",
                "method": method,
                "fqbn": fqbn,
                "port": port,
            }

        else:
            # ESP : choix du type de flash
            method = _ask("Type de flash pour cette carte (serial/ota)", "serial").lower()
            if method not in ("serial", "ota"):
                method = "serial"

            chip = _ask("Type de puce (esp32/esp8266)", "esp32")

            if method == "serial":
                port = _ask("Port série (ex: /dev/ttyUSB0)", "/dev/ttyUSB0")
                baud_str = _ask("Baud rate", "460800")
                addr = _ask("Adresse de flash", "0x1000")

                try:
                    baud = int(baud_str)
                except ValueError:
                    baud = 460800

                board = {
                    "name": name,
                    "family": "esp",
                    "method": "serial",
                    "chip": chip,
                    "port": port,
                    "baud": baud,
                    "address": addr,
                }
            else:
                host = _ask(
                    "Host / IP de l'ESP (ex: 192.168.1.42 ou esp-ota.local)"
                )
                port_str = _ask("Port OTA", "8266")
                password = _ask("Mot de passe OTA (laisser vide si aucun)", "")

                try:
                    ota_port = int(port_str)
                except ValueError:
                    ota_port = 8266

                board = {
                    "name": name,
                    "family": "esp",
                    "method": "ota",
                    "chip": chip,
                    "host": host,
                    "port": ota_port,
                }
                if password:
                    board["password"] = password

        boards.append(board)

    # Configuration Bunnyhop optionnelle
    bunnyhop: Dict[str, Any] = {}
    use_bh = _ask("Configurer un cycle Bunnyhop pour ce profil ? (o/n)", "n").lower()
    if use_bh.startswith("o"):
        mode = _ask("Mode Bunnyhop (sequential/random)", "sequential").lower()
        if mode not in ("sequential", "random"):
            mode = "sequential"
        bunnyhop["mode"] = mode

        every_str = _ask("Intervalle entre deux flashs (secondes)", "10")
        try:
            bunnyhop["every"] = float(every_str)
        except ValueError:
            bunnyhop["every"] = 10.0

        count_str = _ask(
            "Nombre de cycles (0 ou vide = infini)", ""
        ).strip()
        if count_str in ("", "0"):
            bunnyhop["count"] = None
        else:
            try:
                bunnyhop["count"] = int(count_str)
            except ValueError:
                bunnyhop["count"] = None

        # Choix des boards à inclure – menu numéroté
        use_subset = _ask(
            "Limiter Bunnyhop à certaines cartes seulement ? (o/n)", "n"
        ).lower()
        if use_subset.startswith("o") and boards:
            print("Cartes disponibles :")
            for idx, b in enumerate(boards, start=1):
                print(f"  {idx}. {b.get('name', '?')}")

            idx_str = _ask(
                "Entrez les numéros de cartes séparés par des virgules (ex: 1,3)",
                "",
            ).strip()
            if idx_str:
                selected_names: List[str] = []
                for part in idx_str.split(","):
                    part = part.strip()
                    if not part:
                        continue
                    try:
                        i = int(part)
                    except ValueError:
                        print(f"⚠️  Valeur ignorée (pas un nombre): {part}")
                        continue
                    if 1 <= i <= len(boards):
                        name = boards[i - 1].get("name")
                        if name and name not in selected_names:
                            selected_names.append(name)
                    else:
                        print(f"⚠️  Numéro hors limite: {i}")
                if selected_names:
                    bunnyhop["include_boards"] = selected_names
                else:
                    print("⚠️  Aucun numéro valide fourni, toutes les cartes seront utilisées.")

    # Mettre à jour le profil dans le set de profils
    profiles[profile_name] = {}
    if wifi:
        profiles[profile_name]["wifi"] = wifi
    profiles[profile_name]["boards"] = boards
    if bunnyhop:
        profiles[profile_name]["bunnyhop"] = bunnyhop

    new_cfg: Dict[str, Any] = {}
    new_cfg["profiles"] = profiles
    new_cfg["active_profile"] = profile_name

    save_sketch_config(family, sketch_name, new_cfg)


# -----------------------------
# Gestion des profils
# -----------------------------
def list_profiles(family: str, sketch_name: str) -> None:
    """
    Affiche la liste des profils disponibles pour un sketch, et le profil actif.
    """
    cfg = load_sketch_config(family, sketch_name)
    profiles = cfg.get("profiles", {})
    active = cfg.get("active_profile")

    if not profiles:
        print(f"Aucun profil trouvé pour {family}/{sketch_name}.")
        return

    print(f"Profils pour {family}/{sketch_name}:")
    for name in profiles.keys():
        marker = " (actif)" if name == active else ""
        print(f"  - {name}{marker}")


def set_active_profile(family: str, sketch_name: str, profile_name: str) -> None:
    """
    Change le profil actif.
    """
    cfg = load_sketch_config(family, sketch_name)
    profiles = cfg.get("profiles", {})

    if profile_name not in profiles:
        print(f"❌ Profil '{profile_name}' introuvable pour {family}/{sketch_name}.")
        if profiles:
            print("Profils disponibles : " + ", ".join(profiles.keys()))
        return

    cfg["active_profile"] = profile_name
    save_sketch_config(family, sketch_name, cfg)
    print(f"✅ Profil actif mis à '{profile_name}' pour {family}/{sketch_name}.")


def delete_profile(family: str, sketch_name: str, profile_name: str) -> None:
    """
    Supprime un profil de configuration dans flash.yml.
    - Si c'était le profil actif, active un autre.
    - Si plus aucun profil n'existe, supprime active_profile.
    """
    cfg = load_sketch_config(family, sketch_name)
    profiles = cfg.get("profiles", {})

    if profile_name not in profiles:
        print(f"❌ Profil '{profile_name}' introuvable pour {family}/{sketch_name}.")
        if profiles:
            print("Profils disponibles : " + ", ".join(profiles.keys()))
        return

    # Suppression
    del profiles[profile_name]
    print(f"🗑️  Profil '{profile_name}' supprimé.")

    # Cas 1 : Il reste des profils
    if profiles:
        # Si c'était le profil actif → en choisir un autre
        if cfg.get("active_profile") == profile_name:
            new_active = next(iter(profiles.keys()))
            cfg["active_profile"] = new_active
            print(f"➡️  Nouveau profil actif : {new_active}")
    else:
        # Cas 2 : plus aucun profil → supprimer complètement active_profile
        cfg.pop("active_profile", None)
        print("⚠️  Plus aucun profil restant. active_profile retiré.")

    cfg["profiles"] = profiles
    save_sketch_config(family, sketch_name, cfg)


# -----------------------------
# Fonctions de lecture utilisées par la CLI
# -----------------------------
def _get_active_profile_cfg(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """
    Retourne la config du profil actif si profils définis,
    sinon renvoie la config globale (ancien format).
    """
    profiles = cfg.get("profiles")
    if isinstance(profiles, dict) and profiles:
        active_name = cfg.get("active_profile") or next(iter(profiles.keys()))
        return profiles.get(active_name, {})
    return cfg


def get_arduino_defaults(sketch_name: str) -> Dict[str, Any]:
    """
    Récupère les paramètres par défaut pour un sketch Arduino.

    - Nouveau format : cherche la première board avec family=arduino
      dans profiles[active_profile]['boards'].
    - Ancien format : lit directement fqbn / port dans la racine.
    """
    cfg = load_sketch_config("arduino", sketch_name)
    prof_cfg = _get_active_profile_cfg(cfg)
    out: Dict[str, Any] = {}

    boards = prof_cfg.get("boards") or cfg.get("boards")
    if isinstance(boards, list):
        for b in boards:
            if b.get("family") == "arduino":
                if "fqbn" in b:
                    out["fqbn"] = b["fqbn"]
                if "port" in b:
                    out["port"] = b["port"]
                break

    # Compat ancien format
    if not out:
        if "fqbn" in cfg:
            out["fqbn"] = cfg["fqbn"]
        if "port" in cfg:
            out["port"] = cfg["port"]

    return out


def get_esp_serial_defaults(sketch_name: str) -> Dict[str, Any]:
    """
    Paramètres par défaut pour ESP série.

    - Nouveau format : profiles[active]['boards'] avec family=esp, method=serial
    - Ancien format : chip / port / baud / address dans la racine
    """
    cfg = load_sketch_config("esp", sketch_name)
    prof_cfg = _get_active_profile_cfg(cfg)
    out: Dict[str, Any] = {}

    boards = prof_cfg.get("boards") or cfg.get("boards")
    if isinstance(boards, list):
        for b in boards:
            if b.get("family") == "esp" and b.get("method") == "serial":
                if "chip" in b:
                    out["chip"] = b["chip"]
                if "port" in b:
                    out["port"] = b["port"]
                if "baud" in b:
                    out["baud"] = b["baud"]
                if "address" in b:
                    out["address"] = b["address"]
                break

    # Compat ancien format
    if not out:
        if "chip" in cfg:
            out["chip"] = cfg["chip"]
        if "port" in cfg:
            out["port"] = cfg["port"]
        if "baud" in cfg:
            out["baud"] = cfg["baud"]
        if "address" in cfg:
            out["address"] = cfg["address"]

    return out


def get_esp_ota_defaults(sketch_name: str) -> Dict[str, Any]:
    """
    Paramètres par défaut pour ESP OTA.

    - Nouveau format : profiles[active]['boards'] avec family=esp, method=ota
    - Ancien format : host / port / password à la racine
    """
    cfg = load_sketch_config("esp", sketch_name)
    prof_cfg = _get_active_profile_cfg(cfg)
    out: Dict[str, Any] = {}

    boards = prof_cfg.get("boards") or cfg.get("boards")
    if isinstance(boards, list):
        for b in boards:
            if b.get("family") == "esp" and b.get("method") == "ota":
                if "host" in b:
                    out["host"] = b["host"]
                if "port" in b:
                    out["port"] = b["port"]
                if "password" in b:
                    out["password"] = b["password"]
                break

    # Compat ancien format
    if not out:
        if "host" in cfg:
            out["host"] = cfg["host"]
        if "port" in cfg:
            out["port"] = cfg["port"]
        if "password" in cfg:
            out["password"] = cfg["password"]

    return out


def get_bunnyhop_settings(
    family: str, sketch_name: str, profile_name: Optional[str] = None
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Retourne (boards, bunnyhop_cfg) pour un sketch/profil donné.
    - family : "arduino" ou "esp"
    - sketch_name : nom du sketch
    - profile_name : optionnel, sinon utilise le profil actif
    """
    cfg = load_sketch_config(family, sketch_name)
    profiles = cfg.get("profiles", {}) or {}

    if profile_name:
        prof_cfg = profiles.get(profile_name, {})
    else:
        prof_cfg = _get_active_profile_cfg(cfg)

    boards = prof_cfg.get("boards") or []
    bunnyhop = prof_cfg.get("bunnyhop") or {}

    return boards, bunnyhop

