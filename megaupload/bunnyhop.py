import random
import time
from typing import Dict, Any, Optional

from .config import get_bunnyhop_settings
from .arduino import flash_arduino
from .esp import flash_esp_serial, flash_esp_ota
from .events import log_event
from .control import get_disabled_boards


def _describe_board(board: Dict[str, Any]) -> str:
    name = board.get("name", "?")
    family = board.get("family", "?")
    method = board.get("method", "?")
    return f"{name} ({family}/{method})"


def run_bunnyhop(
    family: str,
    sketch_name: str,
    profile_name: Optional[str] = None,
    mode_override: Optional[str] = None,
    every_override: Optional[float] = None,
    count_override: Optional[int] = None,
) -> None:
    """
    Lance un cycle de flashs ("Bunnyhop") pour un sketch + profil.

    - family : "arduino" ou "esp"
    - sketch_name : nom du sketch (blink, ota_demo, etc.)
    - profile_name : profil à utiliser (sinon profil actif)
    - mode_override : "sequential" ou "random", pour forcer le mode
    - every_override : intervalle en secondes entre deux flashs
    - count_override : nombre de cycles (None ou 0 => infini)
    """
    boards, bh_cfg = get_bunnyhop_settings(family, sketch_name, profile_name)

    if not boards:
        print("❌ Aucune carte définie dans ce profil. Configure d'abord des boards.")
        return

    # Appliquer les overrides / valeurs par défaut
    mode = mode_override or bh_cfg.get("mode", "sequential")
    if mode not in ("sequential", "random"):
        mode = "sequential"

    every = every_override if every_override is not None else bh_cfg.get("every", 10.0)
    try:
        every = float(every)
    except (TypeError, ValueError):
        every = 10.0

    raw_count = count_override if count_override is not None else bh_cfg.get("count")
    if raw_count in (None, 0):
        count = None  # None = infini
    else:
        try:
            count = int(raw_count)
        except (TypeError, ValueError):
            count = None

    include = bh_cfg.get("include_boards")
    if isinstance(include, list) and include:
        selected = [b for b in boards if b.get("name") in include]
        if not selected:
            print("⚠️ Aucun des noms dans include_boards ne correspond aux boards de ce profil.")
            print("   On utilisera toutes les cartes du profil.")
            selected = list(boards)
    else:
        selected = list(boards)

    if not selected:
        print("❌ Aucune carte sélectionnée pour Bunnyhop.")
        return

    # Log de démarrage
    log_event(
        "bunnyhop_start",
        {
            "family": family,
            "profile": profile_name,
            "mode": mode,
            "every": every,
            "count": count,
            "boards": [b.get("name") for b in selected],
        },
        sketch=sketch_name,
    )

    # Petit logo Bunnyhop 🐇
    print(r"""
   ____                 
  |  _ ) _   _ _ _  _  _ 
  |  _ \| | | | ' \| || |
  | |_) | |_| | || | __ |
  |____/ \__,_|_||_|\__ |
                    |___/   Bunnyhop is running...
""")

    print(f"Famille      : {family}")
    print(f"Sketch       : {sketch_name}")
    if profile_name:
        print(f"Profil       : {profile_name}")
    print(f"Mode         : {mode}")
    print(f"Intervalle   : {every} s entre deux flashs")
    print(
        f"Nombre de cycles : {'infini (Ctrl+C pour arrêter)' if count is None else count}"
    )
    print("Cartes utilisées :")
    for b in selected:
        print(f"  - {_describe_board(b)}")
    print("\nBunnyhop démarré. Appuie sur Ctrl+C pour arrêter.\n")

    cycle_index = 0
    try:
        while True:
            cycle_index += 1
            print(f"\n===== Cycle {cycle_index} =====")

            sequence = list(selected)
            if mode == "random":
                random.shuffle(sequence)

            total = len(sequence)
            disabled_now = set(get_disabled_boards(sketch_name))

            for idx, board in enumerate(sequence, start=1):
                name = board.get("name", f"board_{idx}")
                print(
                    f"\n--- Étape {idx}/{total} : {_describe_board(board)} ---"
                )

                # Affichage des listes "actifs" / "en attente"
                actifs = [name]
                en_attente = [b.get("name", "?") for b in sequence[idx:]]

                print(f"Actif   : {', '.join(actifs)}")
                if en_attente:
                    print(f"En attente : {', '.join(en_attente)}")
                else:
                    print("En attente : (aucun – fin de cycle)")

                # Si la board est désactivée par l'UI, on saute le flash
                if name in disabled_now:
                    print(f"⏭ Board '{name}' désactivée (coupée dans l'interface). On saute.")
                    log_event(
                        "flash_skipped",
                        {
                            "board": name,
                            "cycle": cycle_index,
                            "step": idx,
                            "reason": "disabled_by_user",
                        },
                        sketch=sketch_name,
                    )
                else:
                    # Log de début de flash
                    log_event(
                        "flash_start",
                        {
                            "board": name,
                            "family": board.get("family"),
                            "method": board.get("method"),
                            "cycle": cycle_index,
                            "step": idx,
                        },
                        sketch=sketch_name,
                    )

                    # Exécution du flash pour cette carte
                    try:
                        _flash_one_board(family, sketch_name, board)
                        print(f"✅ Flash terminé pour {name}")
                        log_event(
                            "flash_ok",
                            {
                                "board": name,
                                "cycle": cycle_index,
                                "step": idx,
                            },
                            sketch=sketch_name,
                        )
                    except SystemExit as e:
                        msg = f"Flash interrompu pour {name} (code de sortie {e.code})."
                        print(f"❌ {msg}")
                        log_event(
                            "flash_error",
                            {
                                "board": name,
                                "cycle": cycle_index,
                                "step": idx,
                                "error": str(e),
                            },
                            sketch=sketch_name,
                        )
                    except Exception as e:
                        msg = f"Erreur inattendue pendant le flash de {name}: {e}"
                        print(f"❌ {msg}")
                        log_event(
                            "flash_error",
                            {
                                "board": name,
                                "cycle": cycle_index,
                                "step": idx,
                                "error": str(e),
                            },
                            sketch=sketch_name,
                        )

                # Pause entre les flashs (sauf éventuellement après la toute dernière)
                if every > 0 and not (idx == total and count is not None and cycle_index >= count):
                    time.sleep(every)

            if count is not None and cycle_index >= count:
                print("\nBunnyhop terminé : nombre de cycles atteint.")
                log_event(
                    "bunnyhop_done",
                    {
                        "reason": "count_reached",
                        "cycle": cycle_index,
                    },
                    sketch=sketch_name,
                )
                break

    except KeyboardInterrupt:
        print("\n⏹ Bunnyhop interrompu par l'utilisateur (Ctrl+C).")
        log_event(
            "bunnyhop_done",
            {
                "reason": "keyboard_interrupt",
                "cycle": cycle_index,
            },
            sketch=sketch_name,
        )


def _flash_one_board(family: str, sketch_name: str, board: Dict[str, Any]) -> None:
    """
    Décide quelle fonction de flash utiliser en fonction de la board.
    On part du principe que:
      - family "arduino" => on utilise flash_arduino
      - family "esp" + method "serial" => flash_esp_serial
      - family "esp" + method "ota"    => flash_esp_ota
    """
    b_family = board.get("family")
    method = board.get("method")

    if b_family == "arduino":
        fqbn = board.get("fqbn")
        port = board.get("port")
        if not fqbn or not port:
            raise SystemExit(
                "❌ Config Arduino incomplète (fqbn/port manquant) pour cette board."
            )
        flash_arduino(sketch_name, fqbn, port)

    elif b_family == "esp":
        chip = board.get("chip")
        if method == "serial":
            port = board.get("port")
            baud = board.get("baud", 460800)
            address = board.get("address", "0x1000")
            if not chip or not port:
                raise SystemExit(
                    "❌ Config ESP série incomplète (chip/port) pour cette board."
                )
            flash_esp_serial(sketch_name, chip, port, baud, address)
        elif method == "ota":
            host = board.get("host")
            port = board.get("port", 8266)
            password = board.get("password")
            if not host:
                raise SystemExit(
                    "❌ Config ESP OTA incomplète (host manquant) pour cette board."
                )
            flash_esp_ota(sketch_name, host, port, password)
        else:
            raise SystemExit(f"❌ Méthode ESP inconnue pour cette board: {method}")
    else:
        raise SystemExit(f"❌ Famille de carte inconnue: {b_family}")

