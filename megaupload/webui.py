from __future__ import annotations
from typing import Optional, Dict, Any, List
import time
from datetime import datetime

from flask import Flask, jsonify, request, render_template_string

from .config import get_bunnyhop_settings
from .events import load_events


DASHBOARD_TEMPLATE = r"""<!doctype html>
<html lang="fr">
  <head>
    <meta charset="utf-8">
    <title>MegaUpload Bunnyhop Web UI</title>
    <style>
      body {
        margin: 0;
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: #111827;
        color: #e5e7eb;
        display: flex;
        flex-direction: column;
        height: 100vh;
      }
      header {
        padding: 12px 16px;
        background: #020617;
        border-bottom: 1px solid #1f2937;
        display: flex;
        justify-content: space-between;
        align-items: center;
      }
      .logo {
        font-weight: 700;
        font-size: 18px;
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .logo-bunny {
        font-size: 20px;
      }
      .tag {
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 11px;
        background: #1f2937;
        color: #9ca3af;
        margin-left: 8px;
      }
      main {
        flex: 1;
        display: grid;
        grid-template-columns: 280px 1fr;
        gap: 1px;
        background: #020617;
      }
      .panel {
        background: #020617;
        padding: 12px;
        display: flex;
        flex-direction: column;
        overflow: hidden;
      }
      .panel + .panel {
        border-left: 1px solid #1f2937;
      }
      h2 {
        font-size: 14px;
        margin: 0 0 8px;
        color: #f9fafb;
        letter-spacing: 0.03em;
        text-transform: uppercase;
      }
      .meta {
        font-size: 12px;
        color: #9ca3af;
        display: flex;
        flex-direction: column;
        gap: 4px;
      }
      .boards-list {
        margin-top: 8px;
        border-radius: 8px;
        border: 1px solid #1f2937;
        overflow: hidden;
        background: #020617;
        flex: 1;
      }
      .board-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 6px 8px;
        font-size: 13px;
        border-bottom: 1px solid #111827;
      }
      .board-row:last-child {
        border-bottom: none;
      }
      .board-name {
        font-weight: 500;
      }
      .status-pill {
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 11px;
      }
      .status-idle {
        background: #111827;
        color: #9ca3af;
      }
      .status-run {
        background: #0f766e;
        color: #ecfdf5;
      }
      .status-ok {
        background: #166534;
        color: #dcfce7;
      }
      .status-err {
        background: #991b1b;
        color: #fee2e2;
      }
      .logs {
        border-radius: 8px;
        border: 1px solid #1f2937;
        background: #020617;
        flex: 1;
        display: flex;
        flex-direction: column;
        overflow: hidden;
      }
      .logs-header {
        padding: 6px 8px;
        border-bottom: 1px solid #111827;
        font-size: 12px;
        color: #9ca3af;
        display: flex;
        justify-content: space-between;
      }
      .logs-body {
        flex: 1;
        overflow-y: auto;
        font-size: 12px;
      }
      .log-line {
        padding: 4px 8px;
        border-bottom: 1px solid #020617;
        white-space: nowrap;
        text-overflow: ellipsis;
        overflow: hidden;
      }
      .log-kind {
        font-weight: 600;
        margin-right: 4px;
      }
      .log-kind-ok {
        color: #4ade80;
      }
      .log-kind-error {
        color: #fca5a5;
      }
      .log-kind-start {
        color: #38bdf8;
      }
      .log-kind-bh {
        color: #c4b5fd;
      }
      .pill {
        display: inline-flex;
        align-items: center;
        padding: 2px 6px;
        border-radius: 999px;
        border: 1px solid #1f2937;
        font-size: 11px;
        color: #9ca3af;
        gap: 4px;
      }
      .pill-dot {
        width: 6px;
        height: 6px;
        border-radius: 999px;
        background: #22c55e;
      }
      footer {
        padding: 4px 10px;
        font-size: 10px;
        color: #6b7280;
        border-top: 1px solid #1f2937;
        background: #020617;
        display: flex;
        justify-content: space-between;
      }
      .error-banner {
        background: #451a1a;
        color: #fecaca;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 12px;
        margin-bottom: 8px;
      }
    </style>
  </head>
  <body>
    <header>
      <div class="logo">
        <span class="logo-bunny">🐇</span>
        <span>MegaUpload Bunnyhop</span>
        <span class="tag" id="sketch-tag"></span>
      </div>
      <div class="pill">
        <span class="pill-dot" id="live-dot"></span>
        <span id="live-text">Live</span>
      </div>
    </header>
    <main>
      <section class="panel">
        <h2>Contrôleurs</h2>
        <div class="meta" id="meta-info">
          <!-- meta info -->
        </div>
        <div class="boards-list" id="boards-list">
          <!-- boards -->
        </div>
      </section>
      <section class="panel">
        <h2>Flux des flashs</h2>
        <div id="error-banner" class="error-banner" style="display:none;"></div>
        <div class="logs">
          <div class="logs-header">
            <span>Événements récents</span>
            <span id="last-update"></span>
          </div>
          <div class="logs-body" id="logs-body">
            <!-- logs -->
          </div>
        </div>
      </section>
    </main>
    <footer>
      <span>q pour quitter Bunnyhop (dans le terminal), Ctrl+C pour arrêter le serveur web</span>
      <span id="footer-status"></span>
    </footer>

    <script>
      let lastStatus = null;

      function statusClass(s) {
        if (s === "run") return "status-run";
        if (s === "ok") return "status-ok";
        if (s === "err") return "status-err";
        return "status-idle";
      }

      function kindClass(k) {
        if (k === "flash_ok") return "log-kind-ok";
        if (k === "flash_error") return "log-kind-error";
        if (k === "flash_start") return "log-kind-start";
        if (k.startsWith("bunnyhop_")) return "log-kind-bh";
        return "";
      }

      async function fetchStatus() {
        try {
          const resp = await fetch("/api/status");
          if (!resp.ok) {
            throw new Error("HTTP " + resp.status);
          }
          const data = await resp.json();
          lastStatus = data;
          renderStatus(data);
          document.getElementById("error-banner").style.display = "none";
        } catch (e) {
          console.error(e);
          document.getElementById("error-banner").textContent =
            "Impossible de récupérer le statut. Vérifie que Bunnyhop tourne et que des événements sont produits.";
          document.getElementById("error-banner").style.display = "block";
          document.getElementById("live-dot").style.background = "#f97316";
          document.getElementById("live-text").textContent = "Pause";
        }
      }

      function renderStatus(data) {
        document.getElementById("sketch-tag").textContent =
          data.family + " / " + data.sketch + (data.profile ? " / " + data.profile : "");

        const meta = [];
        meta.push("Mode : " + data.mode);
        meta.push("Intervalle : " + data.every + "s");
        meta.push("Cycles : " + (data.count === null ? "infini" : data.count));
        document.getElementById("meta-info").innerHTML = meta.join("<br>");

        const boardsDiv = document.getElementById("boards-list");
        boardsDiv.innerHTML = "";
        data.boards.forEach(b => {
          const row = document.createElement("div");
          row.className = "board-row";

          const left = document.createElement("div");
          left.className = "board-name";
          left.textContent = b.name;

          const right = document.createElement("div");
          const pill = document.createElement("span");
          pill.className = "status-pill " + statusClass(b.status);
          pill.textContent = b.status;
          right.appendChild(pill);

          row.appendChild(left);
          row.appendChild(right);
          boardsDiv.appendChild(row);
        });

        const logsDiv = document.getElementById("logs-body");
        logsDiv.innerHTML = "";
        data.events.forEach(ev => {
          const line = document.createElement("div");
          line.className = "log-line";

          const kindSpan = document.createElement("span");
          kindSpan.className = "log-kind " + kindClass(ev.kind);
          kindSpan.textContent = "[" + ev.kind + "]";

          const timeSpan = document.createElement("span");
          timeSpan.style.color = "#6b7280";
          timeSpan.textContent = " " + ev.time + " ";

          const msgSpan = document.createElement("span");
          msgSpan.textContent = ev.message;

          line.appendChild(kindSpan);
          line.appendChild(timeSpan);
          line.appendChild(msgSpan);

          logsDiv.appendChild(line);
        });
        logsDiv.scrollTop = logsDiv.scrollHeight;

        document.getElementById("last-update").textContent =
          "Dernier refresh : " + data.generated_at;
        document.getElementById("footer-status").textContent =
          "Événements dans le fichier : " + data.total_events;

        document.getElementById("live-dot").style.background = "#22c55e";
        document.getElementById("live-text").textContent = "Live";
      }

      fetchStatus();
      setInterval(fetchStatus, 1000);
    </script>
  </body>
</html>
"""


def _human_time(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def build_status(
    family: str,
    sketch_name: str,
    profile_name: Optional[str] = None,
    max_events: int = 80,
) -> Dict[str, Any]:
    boards_cfg, bh_cfg = get_bunnyhop_settings(family, sketch_name, profile_name)
    board_names = [b.get("name", "?") for b in boards_cfg]

    events = load_events()
    # Filtrer pour le sketch
    events = [e for e in events if e.get("sketch") == sketch_name]

    # Statut par board
    board_status: Dict[str, str] = {name: "idle" for name in board_names}

    # Construire logs lisibles
    log_entries: List[Dict[str, Any]] = []

    for ev in events:
        kind = ev.get("kind")
        payload = ev.get("payload", {})
        ts = ev.get("ts", time.time())

        # Mise à jour du status
        if kind in ("flash_start", "flash_ok", "flash_error"):
            bname = payload.get("board")
            if bname in board_status:
                if kind == "flash_start":
                    board_status[bname] = "run"
                elif kind == "flash_ok":
                    board_status[bname] = "ok"
                elif kind == "flash_error":
                    board_status[bname] = "err"

        # Construire une ligne de log
        msg = ""
        if kind == "flash_start":
            msg = f"{payload.get('board')} – cycle {payload.get('cycle')}, step {payload.get('step')}"
        elif kind == "flash_ok":
            msg = f"{payload.get('board')} – OK"
        elif kind == "flash_error":
            msg = f"{payload.get('board')} – {payload.get('error')}"
        elif kind == "bunnyhop_start":
            boards = payload.get("boards") or []
            msg = "Bunnyhop démarré sur: " + ", ".join(boards)
        elif kind == "bunnyhop_done":
            msg = f"Bunnyhop terminé – reason={payload.get('reason')}"
        else:
            msg = str(payload)[:200]

        log_entries.append(
            {
                "kind": kind,
                "time": _human_time(ts),
                "message": msg,
            }
        )

    # On garde seulement les derniers N logs
    log_entries = log_entries[-max_events:]

    status = {
        "family": family,
        "sketch": sketch_name,
        "profile": profile_name,
        "mode": bh_cfg.get("mode", "sequential"),
        "every": bh_cfg.get("every", 10.0),
        "count": bh_cfg.get("count", None),
        "boards": [
            {"name": name, "status": board_status.get(name, "idle")}
            for name in board_names
        ],
        "events": log_entries,
        "total_events": len(events),
        "generated_at": datetime.now().strftime("%H:%M:%S"),
    }
    return status


def run_webui(
    family: str,
    sketch_name: str,
    profile_name: Optional[str] = None,
    host: str = "127.0.0.1",
    port: int = 5000,
) -> None:
    """
    Lance une petite interface web type Node-RED pour monitorer Bunnyhop.

    Ouvre ensuite http://host:port dans ton navigateur.
    """
    app = Flask(__name__)

    @app.route("/")
    def index():
        return render_template_string(DASHBOARD_TEMPLATE)

    @app.route("/api/status")
    def api_status():
        status = build_status(family, sketch_name, profile_name)
        return jsonify(status)

    print(f"🌐 Web UI Bunnyhop lancée sur http://{host}:{port}")
    print(f"   Sketch : {sketch_name} ({family})  Profil : {profile_name or '(actif)'}")
    print("   Ouvre cette URL dans ton navigateur pour voir le dashboard.")
    app.run(host=host, port=port, debug=False)

