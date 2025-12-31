#!/usr/bin/env python3
import argparse
import shutil
import subprocess
from typing import Any

from .paths import SKETCHES_ROOT
from .scheduler import paced_flash
from .arduino import flash_arduino
from .esp import flash_esp_serial, flash_esp_ota
from .config import (
    get_arduino_defaults,
    get_esp_serial_defaults,
    get_esp_ota_defaults,
)


def list_sketches() -> None:
    """Liste les sketchs disponibles dans sketches/arduino et sketches/esp."""
    if not SKETCHES_ROOT.exists():
        print(f"No sketches directory found at {SKETCHES_ROOT}")
        return

    print("Available sketches:\n")
    for family in ("arduino", "esp"):
        family_dir = SKETCHES_ROOT / family
        if not family_dir.is_dir():
            continue

        print(f"[{family}]")
        any_found = False
        for item in sorted(family_dir.iterdir()):
            if item.is_dir():
                any_found = True
                print(f"  - {item.name}")
        if not any_found:
            print("  (none)")
        print()


def _spawn_bunnyhop_terminal(args: Any) -> None:
    """
    Essaie d'ouvrir un nouveau terminal et d'y lancer la commande Bunnyhop.
    """
    # On reconstruit la commande megaupload bunnyhop ... sans le flag --spawn-terminal
    cmd_base = ["megaupload", "bunnyhop", args.family, args.sketch]
    if getattr(args, "profile", None):
        cmd_base += ["--profile", args.profile]
    if getattr(args, "mode", None):
        cmd_base += ["--mode", args.mode]
    if getattr(args, "every", None) is not None:
        cmd_base += ["--every", str(args.every)]
    if getattr(args, "count", None) is not None:
        cmd_base += ["--count", str(args.count)]

    # Différents terminaux possibles sous Linux
    candidates = [
        (["x-terminal-emulator", "-e"], "x-terminal-emulator"),
        (["gnome-terminal", "--"], "gnome-terminal"),
        (["konsole", "-e"], "konsole"),
        (["xfce4-terminal", "-e"], "xfce4-terminal"),
        (["xterm", "-e"], "xterm"),
    ]

    for launcher, name in candidates:
        if shutil.which(name) is not None:
            full_cmd = launcher + cmd_base
            try:
                subprocess.Popen(full_cmd)
                print(f"Lancement de Bunnyhop dans un nouveau terminal via {name}.")
                return
            except Exception as e:
                print(f"⚠️  Échec avec {name}: {e}")

    print("❌ Impossible d'ouvrir un nouveau terminal automatiquement.")
    print("   Lance manuellement cette commande dans une nouvelle fenêtre :")
    print("   " + " ".join(cmd_base))


def parse_args():
    parser = argparse.ArgumentParser(
        description="MegaUpload – gestionnaire de flash Arduino & ESP."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # megaupload list
    sub.add_parser("list", help="Liste les sketchs disponibles.")

    # megaupload config (wizard interactif)
    cfg = sub.add_parser("config", help="Configure un sketch (profil, ports, etc.).")
    cfg.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille de sketch à configurer (arduino ou esp).",
    )
    cfg.add_argument(
        "sketch",
        help="Nom du sketch (dossier sous sketches/arduino ou sketches/esp).",
    )

    # megaupload config-profiles
    cfg_list = sub.add_parser(
        "config-profiles",
        help="Liste les profils de configuration pour un sketch.",
    )
    cfg_list.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille de sketch (arduino ou esp).",
    )
    cfg_list.add_argument(
        "sketch",
        help="Nom du sketch (dossier sous sketches/arduino ou sketches/esp).",
    )

    # megaupload config-use
    cfg_use = sub.add_parser(
        "config-use",
        help="Choisit le profil de configuration actif pour un sketch.",
    )
    cfg_use.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille de sketch (arduino ou esp).",
    )
    cfg_use.add_argument(
        "sketch",
        help="Nom du sketch (dossier sous sketches/arduino ou sketches/esp).",
    )
    cfg_use.add_argument(
        "profile",
        help="Nom du profil à activer.",
    )

    # megaupload config-delete
    cfg_del = sub.add_parser(
        "config-delete",
        help="Supprime un profil d'un sketch.",
    )
    cfg_del.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille du sketch.",
    )
    cfg_del.add_argument(
        "sketch",
        help="Nom du sketch.",
    )
    cfg_del.add_argument(
        "profile",
        help="Nom du profil à supprimer.",
    )

    # megaupload bunnyhop
    bh = sub.add_parser(
        "bunnyhop",
        help="Lance un cycle de flash automatique (Bunnyhop) pour un sketch/profil.",
    )
    bh.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille du sketch (arduino ou esp).",
    )
    bh.add_argument(
        "sketch",
        help="Nom du sketch (dossier sous sketches/...).",
    )
    bh.add_argument(
        "--profile",
        help="Nom du profil à utiliser (sinon profil actif).",
        default=None,
    )
    bh.add_argument(
        "--mode",
        choices=["sequential", "random"],
        default=None,
        help="Force le mode Bunnyhop (sinon prend la valeur de la config).",
    )
    bh.add_argument(
        "--every",
        type=float,
        default=None,
        help="Intervalle en secondes entre deux flashs (override).",
    )
    bh.add_argument(
        "--count",
        type=int,
        default=None,
        help="Nombre de cycles (override). 0 ou None = infini.",
    )
    bh.add_argument(
        "--spawn-terminal",
        action="store_true",
        help="Lancer Bunnyhop dans une nouvelle fenêtre de terminal.",
    )

    # megaupload bunnyhop-ui (bunnyhop + webnodes ensemble)
    bh_ui = sub.add_parser(
        "bunnyhop-ui",
        help="Lance Bunnyhop dans un nouveau terminal et WebNodes dans celui-ci.",
    )
    bh_ui.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille du sketch (arduino ou esp).",
    )
    bh_ui.add_argument(
        "sketch",
        help="Nom du sketch (dossier sous sketches/...).",
    )
    bh_ui.add_argument(
        "--profile",
        help="Nom du profil à utiliser (sinon profil actif).",
        default=None,
    )
    bh_ui.add_argument(
        "--mode",
        choices=["sequential", "random"],
        default=None,
        help="Force le mode Bunnyhop (sinon prend la valeur de la config).",
    )
    bh_ui.add_argument(
        "--every",
        type=float,
        default=None,
        help="Intervalle en secondes entre deux flashs (override).",
    )
    bh_ui.add_argument(
        "--count",
        type=int,
        default=None,
        help="Nombre de cycles (override). 0 ou None = infini.",
    )
    bh_ui.add_argument(
        "--host",
        default="127.0.0.1",
        help="Adresse d'écoute du serveur WebNodes (par défaut: 127.0.0.1).",
    )
    bh_ui.add_argument(
        "--port",
        type=int,
        default=5050,
        help="Port du serveur WebNodes (par défaut: 5050).",
    )

    # megaupload monitor (TUI terminal)
    mon = sub.add_parser(
        "monitor",
        help="Affiche un tableau de bord temps réel des flashs (façon Node-RED, dans le terminal).",
    )
    mon.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille du sketch.",
    )
    mon.add_argument(
        "sketch",
        help="Nom du sketch.",
    )
    mon.add_argument(
        "--profile",
        help="Profil à suivre (sinon profil actif).",
        default=None,
    )

    # megaupload webui (dashboard web)
    web = sub.add_parser(
        "webui",
        help="Lance une interface web pour visualiser Bunnyhop (type Node-RED).",
    )
    web.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille du sketch.",
    )
    web.add_argument(
        "sketch",
        help="Nom du sketch.",
    )
    web.add_argument(
        "--profile",
        help="Profil à suivre (sinon profil actif).",
        default=None,
    )
    web.add_argument(
        "--host",
        default="127.0.0.1",
        help="Adresse d'écoute du serveur web (par défaut: 127.0.0.1).",
    )
    web.add_argument(
        "--port",
        type=int,
        default=5000,
        help="Port du serveur web (par défaut: 5000).",
    )

    # megaupload webnodes (interface nodes)
    wn = sub.add_parser(
        "webnodes",
        help="Interface web en mode 'nodes' pour visualiser Bunnyhop et couper des contrôleurs.",
    )
    wn.add_argument(
        "family",
        choices=["arduino", "esp"],
        help="Famille du sketch.",
    )
    wn.add_argument(
        "sketch",
        help="Nom du sketch.",
    )
    wn.add_argument(
        "--profile",
        help="Profil à suivre (sinon profil actif).",
        default=None,
    )
    wn.add_argument(
        "--host",
        default="127.0.0.1",
        help="Adresse d'écoute du serveur web (par défaut: 127.0.0.1).",
    )
    wn.add_argument(
        "--port",
        type=int,
        default=5050,
        help="Port du serveur web (par défaut: 5050).",
    )

    # megaupload flash-arduino
    flash_ard = sub.add_parser("flash-arduino", help="Flashe un sketch Arduino via série.")
    flash_ard.add_argument("sketch")
    flash_ard.add_argument("--fqbn", default=None)
    flash_ard.add_argument("--port", default=None)
    flash_ard.add_argument("--every", type=float)
    flash_ard.add_argument("--count", type=int)

    # megaupload flash-esp-serial
    flash_esps = sub.add_parser("flash-esp-serial", help="Flashe un ESP en série.")
    flash_esps.add_argument("sketch")
    flash_esps.add_argument("--chip", default=None)
    flash_esps.add_argument("--port", default=None)
    flash_esps.add_argument("--baud", type=int, default=None)
    flash_esps.add_argument("--address", default=None)
    flash_esps.add_argument("--every", type=float)
    flash_esps.add_argument("--count", type=int)

    # megaupload flash-esp-ota
    flash_espo = sub.add_parser("flash-esp-ota", help="Flashe un ESP via OTA.")
    flash_espo.add_argument("sketch")
    flash_espo.add_argument("--host", default=None)
    flash_espo.add_argument("--port", type=int, default=None)
    flash_espo.add_argument("--password", default=None)
    flash_espo.add_argument("--every", type=float)
    flash_espo.add_argument("--count", type=int)

    return parser.parse_args()


def main():
    args = parse_args()

    # ---------- LIST ----------
    if args.command == "list":
        return list_sketches()

    # ---------- CONFIG WIZARD ----------
    if args.command == "config":
        from .config import run_config_wizard
        return run_config_wizard(args.family, args.sketch)

    # ---------- CONFIG PROFILES ----------
    if args.command == "config-profiles":
        from .config import list_profiles
        return list_profiles(args.family, args.sketch)

    # ---------- CONFIG USE ----------
    if args.command == "config-use":
        from .config import set_active_profile
        return set_active_profile(args.family, args.sketch, args.profile)

    # ---------- CONFIG DELETE ----------
    if args.command == "config-delete":
        from .config import delete_profile
        return delete_profile(args.family, args.sketch, args.profile)

    # ---------- BUNNYHOP ----------
    if args.command == "bunnyhop":
        if getattr(args, "spawn_terminal", False):
            return _spawn_bunnyhop_terminal(args)
        from .bunnyhop import run_bunnyhop

        return run_bunnyhop(
            args.family,
            args.sketch,
            profile_name=args.profile,
            mode_override=args.mode,
            every_override=args.every,
            count_override=args.count,
        )

    # ---------- BUNNYHOP-UI (bunnyhop + webnodes) ----------
    if args.command == "bunnyhop-ui":
        # 1) Lancer Bunnyhop dans un nouveau terminal
        _spawn_bunnyhop_terminal(args)

        # 2) Lancer WebNodes dans ce terminal-ci
        from .webnodes import run_webnodes

        return run_webnodes(
            args.family,
            args.sketch,
            profile_name=args.profile,
            host=args.host,
            port=args.port,
        )

    # ---------- MONITOR (TUI) ----------
    if args.command == "monitor":
        from .monitor import run_monitor
        return run_monitor(args.family, args.sketch, profile_name=args.profile)

    # ---------- WEBUI ----------
    if args.command == "webui":
        from .webui import run_webui
        return run_webui(
            args.family,
            args.sketch,
            profile_name=args.profile,
            host=args.host,
            port=args.port,
        )

    # ---------- WEBNODES ----------
    if args.command == "webnodes":
        from .webnodes import run_webnodes
        return run_webnodes(
            args.family,
            args.sketch,
            profile_name=args.profile,
            host=args.host,
            port=args.port,
        )

    # ---------- ARDUINO ----------
    if args.command == "flash-arduino":
        cfg = get_arduino_defaults(args.sketch)

        fqbn = args.fqbn or cfg.get("fqbn") or "arduino:avr:uno"
        port = args.port or cfg.get("port")

        if port is None:
            raise SystemExit(
                "❌ Aucun port série donné.\n"
                "   Ajoute --port ou définis 'port:' dans flash.yml"
            )

        def job():
            flash_arduino(args.sketch, fqbn, port)

        return paced_flash(job, args.every, args.count)

    # ---------- ESP SERIAL ----------
    if args.command == "flash-esp-serial":
        cfg = get_esp_serial_defaults(args.sketch)

        chip = args.chip or cfg.get("chip")
        port = args.port or cfg.get("port")
        baud = args.baud or cfg.get("baud", 460800)
        address = args.address or cfg.get("address", "0x1000")

        if not chip or not port:
            raise SystemExit(
                "❌ Paramètres ESP série incomplets.\n"
                "   Il faut au minimum:\n"
                "     --chip (esp32/esp8266)\n"
                "     --port (/dev/ttyUSB0 ...)\n"
                "   Ou ajoute-les dans flash.yml."
            )

        def job():
            flash_esp_serial(args.sketch, chip, port, baud, address)

        return paced_flash(job, args.every, args.count)

    # ---------- ESP OTA ----------
    if args.command == "flash-esp-ota":
        cfg = get_esp_ota_defaults(args.sketch)

        host = args.host or cfg.get("host")
        port = args.port or cfg.get("port", 8266)
        password = args.password or cfg.get("password")

        if not host:
            raise SystemExit(
                "❌ Aucun host OTA fourni.\n"
                "   Ajoute --host ou définis 'host:' dans flash.yml."
            )

        def job():
            flash_esp_ota(args.sketch, host, port, password)

        return paced_flash(job, args.every, args.count)

