import curses
import json
import time
from typing import Dict, Any, List, Optional

from .events import EVENT_LOG
from .config import get_bunnyhop_settings


def _load_all_events() -> List[Dict[str, Any]]:
    if not EVENT_LOG.exists():
        return []
    out: List[Dict[str, Any]] = []
    try:
        with EVENT_LOG.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except Exception:
        return []
    return out


def _tail_events(last_pos: int) -> (List[Dict[str, Any]], int):
    """
    Lit les nouveaux événements à partir d'une position fichier donnée.
    Retourne (events, new_pos).
    """
    events: List[Dict[str, Any]] = []
    if not EVENT_LOG.exists():
        return events, last_pos

    with EVENT_LOG.open("r", encoding="utf-8") as f:
        f.seek(last_pos)
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        new_pos = f.tell()
    return events, new_pos


def _status_color(kind: str) -> str:
    if kind == "flash_ok":
        return "ok"
    if kind == "flash_error":
        return "err"
    if kind == "flash_start":
        return "run"
    return "other"


def run_monitor(
    family: str,
    sketch_name: str,
    profile_name: Optional[str] = None,
    refresh: float = 0.5,
) -> None:
    """
    Affiche une vue temps réel des événements Bunnyhop pour un sketch/profil.

    - family : "arduino" / "esp"
    - sketch_name : nom du sketch
    - profile_name : profil (si None, profil actif)
    """

    boards_cfg, bh_cfg = get_bunnyhop_settings(family, sketch_name, profile_name)
    board_names = [b.get("name", "?") for b in boards_cfg]

    def _curses_main(stdscr):
        curses.curs_set(0)  # pas de curseur
        stdscr.nodelay(True)

        last_pos = 0
        board_status: Dict[str, Dict[str, Any]] = {
            name: {"status": "idle", "ts": 0.0} for name in board_names
        }
        log_lines: List[str] = []

        while True:
            height, width = stdscr.getmaxyx()
            stdscr.erase()

            # Header
            header = f"MegaUpload Monitor – {sketch_name} ({family})"
            if profile_name:
                header += f" – profil: {profile_name}"
            stdscr.addstr(0, 0, header[: width - 1])

            mode = bh_cfg.get("mode", "sequential")
            every = bh_cfg.get("every", 10.0)
            stdscr.addstr(1, 0, f"Mode: {mode} | Intervalle: {every}s")

            stdscr.addstr(2, 0, "-" * (width - 1))

            # Colonne boards
            stdscr.addstr(3, 0, "Cartes:")
            row = 4
            for name in board_names:
                st = board_status.get(name, {})
                status = st.get("status", "idle")
                status_char = {
                    "idle": "·",
                    "run": "▶",
                    "ok": "✔",
                    "err": "✖",
                }.get(status, "?")
                line = f" {status_char} {name} [{status}]"
                stdscr.addstr(row, 0, line[: width // 2 - 1])
                row += 1

            # Logs (dernières lignes)
            log_start = row + 1
            if log_start < height - 1:
                stdscr.addstr(log_start, 0, "-" * (width - 1))
                stdscr.addstr(log_start + 1, 0, "Logs récents:")
                max_log_lines = height - (log_start + 3)
                for i, l in enumerate(log_lines[-max_log_lines:]):
                    stdscr.addstr(log_start + 2 + i, 0, l[: width - 1])

            stdscr.refresh()

            # Lecture des nouveaux événements
            events, last_pos = _tail_events(last_pos)
            for ev in events:
                if ev.get("sketch") != sketch_name:
                    continue
                kind = ev.get("kind")
                payload = ev.get("payload", {})
                ts = ev.get("ts", time.time())

                if kind in ("flash_start", "flash_ok", "flash_error"):
                    bname = payload.get("board")
                    if bname in board_status:
                        if kind == "flash_start":
                            board_status[bname]["status"] = "run"
                        elif kind == "flash_ok":
                            board_status[bname]["status"] = "ok"
                        elif kind == "flash_error":
                            board_status[bname]["status"] = "err"
                        board_status[bname]["ts"] = ts

                # Ajouter une ligne de log lisible
                if kind == "flash_start":
                    log_lines.append(
                        f"[flash_start] {payload.get('board')} – cycle {payload.get('cycle')}, step {payload.get('step')}"
                    )
                elif kind == "flash_ok":
                    log_lines.append(
                        f"[flash_ok] {payload.get('board')} – OK"
                    )
                elif kind == "flash_error":
                    log_lines.append(
                        f"[flash_error] {payload.get('board')} – {payload.get('error')}"
                    )
                elif kind == "bunnyhop_start":
                    log_lines.append(
                        f"[bunnyhop_start] boards={','.join(payload.get('boards') or [])}"
                    )
                elif kind == "bunnyhop_done":
                    log_lines.append(
                        f"[bunnyhop_done] reason={payload.get('reason')}"
                    )

            # Sortie si 'q' appuyé
            try:
                ch = stdscr.getch()
                if ch == ord("q"):
                    break
            except Exception:
                pass

            time.sleep(refresh)

    curses.wrapper(_curses_main)

