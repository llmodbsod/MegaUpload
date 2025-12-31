from __future__ import annotations
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

# Dossier où on va stocker les logs d'événements
EVENT_DIR = Path.home() / ".megaupload"
EVENT_DIR.mkdir(parents=True, exist_ok=True)
EVENT_LOG = EVENT_DIR / "events.log"


def log_event(kind: str, payload: Dict[str, Any], *, sketch: Optional[str] = None) -> None:
    """
    Ajoute un événement JSONL dans le fichier events.log.

    kind: type d'événement (ex: 'bunnyhop_start', 'flash_start', 'flash_ok', 'flash_error')
    payload: dict avec des infos (board, profil, message, etc.)
    sketch: nom du sketch concerné (optionnel mais conseillé)
    """
    record: Dict[str, Any] = {
        "ts": time.time(),
        "kind": kind,
        "sketch": sketch,
        "payload": payload,
    }
    try:
        with EVENT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception as e:
        # On évite que le logging casse tout
        print(f"⚠️  Impossible d'écrire l'événement dans {EVENT_LOG}: {e}")


def load_events() -> List[Dict[str, Any]]:
    """Charge tous les événements (utilisé par le monitor / webui)."""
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


def tail_events(last_pos: int) -> Tuple[List[Dict[str, Any]], int]:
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

