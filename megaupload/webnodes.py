from __future__ import annotations
from typing import Optional, Dict, Any, List
from datetime import datetime
import time

from flask import Flask, jsonify, render_template_string, request

from .config import get_bunnyhop_settings
from .events import load_events
from .control import get_disabled_boards, set_board_disabled


TEMPLATE = r"""<!doctype html>
<html lang="fr">
  <head>
    <meta charset="utf-8">
    <title> BunnyHop View</title>
    <style>
      body {
        margin: 0;
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: #020617;
        color: #e5e7eb;
        height: 100vh;
        display: flex;
        flex-direction: column;
      }
      header {
        padding: 10px 16px;
        background: #020617;
        border-bottom: 1px solid #1f2937;
        display: flex;
        justify-content: space-between;
        align-items: center;
      }
      .logo {
        display: flex;
        align-items: center;
        gap: 8px;
        font-weight: 600;
      }
      .bunny-img {
        width: 32px;
        height: 32px;
        transition: transform 0.25s ease;
      }
      @keyframes bunny-hop {
        0%   { transform: translateY(0); }
        30%  { transform: translateY(-6px); }
        60%  { transform: translateY(0); }
        100% { transform: translateY(0); }
      }
      .bunny-hop {
        animation: bunny-hop 0.6s infinite;
      }
      .tag {
        font-size: 11px;
        border-radius: 999px;
        border: 1px solid #1f2937;
        padding: 2px 8px;
        color: #9ca3af;
      }
      main {
        flex: 1;
        display: flex;
        position: relative;
        overflow: hidden;
      }
      svg {
        position: absolute;
        inset: 0;
        pointer-events: none;
      }
      .layout {
        display: flex;
        flex: 1;
        padding: 16px 20px;
        gap: 20px;
        box-sizing: border-box;
      }
      .graph-area {
        flex: 2;
        display: flex;
        justify-content: center;
        align-items: center;
      }
      .side-panel {
        flex: 1;
        max-width: 320px;
        min-width: 260px;
        border-radius: 12px;
        border: 1px solid #1f2937;
        background: #020617;
        box-shadow: 0 10px 40px rgba(0,0,0,0.5);
        padding: 10px 12px;
        display: flex;
        flex-direction: column;
      }
      .side-title {
        font-size: 13px;
        font-weight: 600;
        margin-bottom: 4px;
      }
      .side-sub {
        font-size: 11px;
        color: #9ca3af;
        margin-bottom: 6px;
      }
      .side-section-title {
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #9ca3af;
        margin-top: 8px;
        margin-bottom: 4px;
      }
      .side-chip-row {
        display: flex;
        gap: 6px;
        flex-wrap: wrap;
        margin-bottom: 4px;
      }
      .side-chip {
        font-size: 10px;
        border-radius: 999px;
        border: 1px solid #1f2937;
        padding: 2px 6px;
        color: #9ca3af;
      }
      .side-chip-primary {
        border-color: #22c55e;
        color: #bbf7d0;
      }
      .side-chip-danger {
        border-color: #f97316;
        color: #fed7aa;
      }
      .side-logs {
        margin-top: 6px;
        border-radius: 8px;
        border: 1px solid #111827;
        background: #020617;
        flex: 1;
        display: flex;
        flex-direction: column;
        overflow: hidden;
      }
      .side-logs-header {
        padding: 4px 8px;
        border-bottom: 1px solid #111827;
        font-size: 11px;
        color: #9ca3af;
        display: flex;
        justify-content: space-between;
      }
      .side-logs-body {
        flex: 1;
        overflow-y: auto;
        font-size: 11px;
      }
      .side-log-line {
        padding: 3px 8px;
        border-bottom: 1px solid #020617;
        white-space: nowrap;
        text-overflow: ellipsis;
        overflow: hidden;
      }
      .side-log-kind {
        font-weight: 600;
        margin-right: 4px;
      }
      .side-log-kind-ok {
        color: #4ade80;
      }
      .side-log-kind-error {
        color: #fca5a5;
      }
      .side-log-kind-start {
        color: #38bdf8;
      }
      .side-log-kind-skip {
        color: #facc15;
      }
      .side-empty {
        font-size: 11px;
        color: #6b7280;
        padding: 6px 4px;
      }

      .node-container {
        display: flex;
        align-items: center;
        gap: 80px;
        position: relative;
      }
      .node {
        border-radius: 12px;
        padding: 10px 14px;
        min-width: 160px;
        background: #020617;
        border: 1px solid #1f2937;
        box-shadow: 0 10px 40px rgba(0,0,0,0.5);
        position: relative;
      }
      .node-title {
        font-size: 13px;
        font-weight: 600;
        margin-bottom: 4px;
      }
      .node-sub {
        font-size: 11px;
        color: #9ca3af;
      }
      .node-mega {
        background: radial-gradient(circle at top left, #22c55e22, #020617);
      }
      .node-board {
        cursor: pointer;
        transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease, background 0.15s ease;
      }
      .node-board:hover {
        transform: translateY(-2px);
        box-shadow: 0 15px 50px rgba(0,0,0,0.6);
        border-color: #4b5563;
      }
      .node-board-selected {
        border-color: #eab308;
        box-shadow: 0 0 0 1px rgba(234, 179, 8, 0.5), 0 15px 50px rgba(0,0,0,0.7);
      }

      /* Animations visuelles des nodes */
      @keyframes pulse-run {
        0%   { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.6); }
        70%  { box-shadow: 0 0 0 12px rgba(34, 197, 94, 0); }
        100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }
      }
      @keyframes glow-ok {
        0%   { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.0); }
        50%  { box-shadow: 0 0 18px 0 rgba(16, 185, 129, 0.6); }
        100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.0); }
      }
      @keyframes shake-err {
        0%   { transform: translateX(0); }
        20%  { transform: translateX(-3px); }
        40%  { transform: translateX(3px); }
        60%  { transform: translateX(-2px); }
        80%  { transform: translateX(2px); }
        100% { transform: translateX(0); }
      }

      .node-board-running {
        animation: pulse-run 1.2s infinite;
        border-color: #22c55e;
      }
      .node-board-ok {
        animation: glow-ok 0.9s ease-out;
        border-color: #16a34a;
      }
      .node-board-err {
        animation: shake-err 0.5s;
        border-color: #b91c1c;
      }
      .node-board-off {
        opacity: 0.55;
        border-style: dashed;
      }

      .node-status {
        margin-top: 6px;
        font-size: 11px;
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 6px;
        border-radius: 999px;
      }
      .status-idle { background: #111827; color: #9ca3af; }
      .status-run  { background: #0f766e; color: #ecfdf5; }
      .status-ok   { background: #166534; color: #dcfce7; }
      .status-err  { background: #991b1b; color: #fee2e2; }
      .status-off  { background: #4b5563; color: #e5e7eb; }

      .node-dot {
        width: 6px;
        height: 6px;
        border-radius: 999px;
        background: currentColor;
      }

      .boards-column {
        display: flex;
        flex-direction: column;
        gap: 14px;
        position: relative;
      }

      .link-serial {
        stroke: #4ade80;
        stroke-width: 2;
      }
      .link-esp {
        stroke: #facc15;
        stroke-width: 2;
        stroke-dasharray: 6 4;
      }
      .link-off {
        stroke: #6b7280;
        stroke-width: 2;
        stroke-dasharray: 2 4;
      }

      /* Feedback visuel sur les liens */
      @keyframes flow-run {
        0%   { stroke-dashoffset: 0;   }
        100% { stroke-dashoffset: 20;  }
      }
      .link-active {
        filter: drop-shadow(0 0 6px rgba(34, 197, 94, 0.8));
        stroke-width: 2.4;
        stroke-dasharray: 10 6;
        animation: flow-run 0.8s linear infinite;
      }
      .link-error {
        filter: drop-shadow(0 0 6px rgba(248, 113, 113, 0.8));
        stroke-width: 2.4;
      }

      footer {
        padding: 4px 12px;
        font-size: 10px;
        color: #6b7280;
        border-top: 1px solid #1f2937;
        background: #020617;
        display: flex;
        justify-content: space-between;
      }

      .hint {
        font-size: 11px;
        color: #9ca3af;
        margin-top: 4px;
      }
      .hint span {
        color: #eab308;
      }
    </style>
  </head>
  <body>
    <header>
      <div class="logo">
        <img id="bunny-icon" class="bunny-img" src="/static/bunny_idle.png" alt="bunny">
        <span>BunnyHop</span>
        <span class="tag" id="tag-sketch"></span>
      </div>
      <div class="hint">
        Cliquer sur un node de contrôleur pour <span>couper / réactiver</span> le flash et voir les détails.
      </div>
    </header>

    <main>
      <svg id="links-svg"></svg>
      <div class="layout">
        <div class="graph-area">
          <div class="node-container">
            <div class="node node-mega" id="mega-node">
              <div class="node-title">MegaUpload</div>
              <div class="node-sub" id="mega-sub"></div>
              <div class="node-status status-run">
                <span class="node-dot"></span>
                <span>Bunnyhop</span>
              </div>
            </div>
            <div class="boards-column" id="boards-column">
            </div>
          </div>
        </div>
        <aside class="side-panel">
          <div class="side-title" id="panel-title">Aucun contrôleur sélectionné</div>
          <div class="side-sub" id="panel-sub">
            Clique sur un node à droite pour voir ses détails en temps réel.
          </div>
          <div class="side-section-title">Infos</div>
          <div class="side-chip-row" id="panel-chips">
            <!-- chips -->
          </div>
          <div class="side-section-title">Événements récents</div>
          <div class="side-logs">
            <div class="side-logs-header">
              <span id="panel-logs-label">Aucun contrôleur</span>
              <span id="panel-logs-count"></span>
            </div>
            <div class="side-logs-body" id="panel-logs-body">
              <div class="side-empty">
                Les logs de flash de la carte sélectionnée apparaîtront ici.
              </div>
            </div>
          </div>
        </aside>
      </div>
    </main>

    <footer>
      <span>Assure-toi que Bunnyhop tourne pour voir les états évoluer en temps réel.</span>
      <span id="footer-info"></span>
    </footer>

    <script>
      let state = null;
      let selectedBoard = null;

      function statusClass(s) {
        if (s === "off") return "status-off";
        if (s === "run") return "status-run";
        if (s === "ok") return "status-ok";
        if (s === "err") return "status-err";
        return "status-idle";
      }

      function nodeAnimClass(b) {
        if (b.disabled) return "node-board-off";
        if (b.status === "run") return "node-board-running";
        if (b.status === "err") return "node-board-err";
        if (b.status === "ok") return "node-board-ok";
        return "";
      }

      function logKindClass(k) {
        if (k === "flash_ok") return "side-log-kind-ok";
        if (k === "flash_error") return "side-log-kind-error";
        if (k === "flash_start") return "side-log-kind-start";
        if (k === "flash_skipped") return "side-log-kind-skip";
        return "";
      }

      async function fetchStatus() {
        try {
          const resp = await fetch("/api/nodes");
          const data = await resp.json();
          state = data;
          renderAll(data);
        } catch (e) {
          console.error(e);
        }
      }

      async function toggleBoard(name) {
        try {
          await fetch("/api/toggle-board", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ board: name }),
          });
          // On garde le node sélectionné
          selectedBoard = name;
          await fetchStatus();
        } catch (e) {
          console.error(e);
        }
      }

      function renderAll(data) {
        document.getElementById("tag-sketch").textContent =
          data.family + " / " + data.sketch + (data.profile ? " / " + data.profile : "");

        document.getElementById("mega-sub").textContent =
          "Mode: " + data.mode + " – Intervalle: " + data.every + "s";

        // Lapin : saute si au moins un contrôleur flashe, sinon il s'assoit
        const bunny = document.getElementById("bunny-icon");
        if (bunny) {
          const anyRunning = data.boards.some(
            (b) => !b.disabled && b.status === "run"
          );
          if (anyRunning) {
            bunny.src = "/static/bunny_jump.png";
            bunny.classList.add("bunny-hop");
          } else {
            bunny.src = "/static/bunny_idle.png";
            bunny.classList.remove("bunny-hop");
          }
        }

        // Countdown affiché dans le footer
        let countdown = "";
        if (typeof data.next_in === "number" && data.next_in >= 0) {
          countdown = " • Prochain flash dans " + data.next_in.toFixed(1).replace(".", ",") + " s";
        }
        document.getElementById("footer-info").textContent =
          "Dernier refresh: " + data.generated_at + countdown;

        renderNodes(data);
        renderSidePanel(data);
      }

      function renderNodes(data) {
        const col = document.getElementById("boards-column");
        col.innerHTML = "";

        data.boards.forEach(b => {
          const node = document.createElement("div");
          node.className = "node node-board " + nodeAnimClass(b);
          if (selectedBoard === b.name) {
            node.className += " node-board-selected";
          }
          node.dataset.boardName = b.name;

          const title = document.createElement("div");
          title.className = "node-title";
          title.textContent = b.name;

          const sub = document.createElement("div");
          sub.className = "node-sub";
          sub.textContent =
            b.family + " / " + b.method + (b.disabled ? " – coupé" : "");

          const status = document.createElement("div");
          status.className = "node-status " + statusClass(b.disabled ? "off" : b.status);
          const dot = document.createElement("span");
          dot.className = "node-dot";
          const label = document.createElement("span");
          label.textContent = b.disabled ? "off" : b.status;
          status.appendChild(dot);
          status.appendChild(label);

          node.appendChild(title);
          node.appendChild(sub);
          node.appendChild(status);

          node.addEventListener("click", () => {
            toggleBoard(b.name);
          });

          col.appendChild(node);
        });

        drawLinks();
      }

      function renderSidePanel(data) {
        const title = document.getElementById("panel-title");
        const sub = document.getElementById("panel-sub");
        const chips = document.getElementById("panel-chips");
        const logsBody = document.getElementById("panel-logs-body");
        const logsLabel = document.getElementById("panel-logs-label");
        const logsCount = document.getElementById("panel-logs-count");

        chips.innerHTML = "";
        logsBody.innerHTML = "";

        if (!selectedBoard) {
          title.textContent = "Aucun contrôleur sélectionné";
          sub.textContent = "Clique sur un node à droite pour voir ses détails en temps réel.";
          logsLabel.textContent = "Aucun contrôleur";
          logsCount.textContent = "";
          const empty = document.createElement("div");
          empty.className = "side-empty";
          empty.textContent = "Les logs de flash de la carte sélectionnée apparaîtront ici.";
          logsBody.appendChild(empty);
          return;
        }

        const info = data.boards.find(b => b.name === selectedBoard);
        const events = (data.board_events && data.board_events[selectedBoard]) || [];

        if (!info) {
          title.textContent = selectedBoard;
          sub.textContent = "Contrôleur non trouvé dans ce profil.";
          logsLabel.textContent = selectedBoard;
          logsCount.textContent = "";
          const empty = document.createElement("div");
          empty.className = "side-empty";
          empty.textContent = "Cette carte n'est pas présente dans la configuration actuelle.";
          logsBody.appendChild(empty);
          return;
        }

        title.textContent = info.name;
        sub.textContent = info.family + " / " + info.method + (info.disabled ? " – coupé" : "");

        // Chips
        const chipFamily = document.createElement("span");
        chipFamily.className = "side-chip side-chip-primary";
        chipFamily.textContent = info.family;

        const chipMethod = document.createElement("span");
        chipMethod.className = "side-chip";
        chipMethod.textContent = "flash: " + info.method;

        const chipStatus = document.createElement("span");
        chipStatus.className = "side-chip";
        chipStatus.textContent = "status: " + (info.disabled ? "off" : info.status);

        if (info.disabled) {
          const chipOff = document.createElement("span");
          chipOff.className = "side-chip side-chip-danger";
          chipOff.textContent = "coupé par l'utilisateur";
          chips.appendChild(chipOff);
        }

        chips.appendChild(chipFamily);
        chips.appendChild(chipMethod);
        chips.appendChild(chipStatus);

        // Logs
        logsLabel.textContent = info.name;
        logsCount.textContent = events.length ? (events.length + " événements") : "0 événement";

        if (!events.length) {
          const empty = document.createElement("div");
          empty.className = "side-empty";
          empty.textContent = "Aucun événement enregistré pour ce contrôleur.";
          logsBody.appendChild(empty);
          return;
        }

        events.forEach(ev => {
          const line = document.createElement("div");
          line.className = "side-log-line";

          const kindSpan = document.createElement("span");
          kindSpan.className = "side-log-kind " + logKindClass(ev.kind);
          kindSpan.textContent = "[" + ev.kind + "]";

          const timeSpan = document.createElement("span");
          timeSpan.style.color = "#6b7280";
          timeSpan.textContent = " " + ev.time + " ";

          const msgSpan = document.createElement("span");
          msgSpan.textContent = ev.message;

          line.appendChild(kindSpan);
          line.appendChild(timeSpan);
          line.appendChild(msgSpan);

          logsBody.appendChild(line);
        });

        logsBody.scrollTop = logsBody.scrollHeight;
      }

      function drawLinks() {
        const svg = document.getElementById("links-svg");
        svg.innerHTML = "";

        const mega = document.getElementById("mega-node");
        const boards = document.querySelectorAll(".node-board");
        if (!mega || boards.length === 0) return;

        const svgRect = svg.getBoundingClientRect();
        const megaRect = mega.getBoundingClientRect();

        boards.forEach(node => {
          const boardName = node.dataset.boardName;
          const info = state.boards.find(b => b.name === boardName);
          if (!info) return;

          const r = node.getBoundingClientRect();

          const x1 = megaRect.right - svgRect.left;
          const y1 = megaRect.top + megaRect.height / 2 - svgRect.top;

          const x2 = r.left - svgRect.left;
          const y2 = r.top + r.height / 2 - svgRect.top;

          const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
          const dx = (x2 - x1) * 0.4;
          const d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
          path.setAttribute("d", d);

          let cls = "";
          if (info.disabled) {
            cls = "link-off";
          } else if (info.link_type === "serial") {
            cls = "link-serial";
          } else {
            cls = "link-esp";
          }

          if (!info.disabled) {
            if (info.status === "run") {
              cls += " link-active";
            } else if (info.status === "err") {
              cls += " link-error";
            }
          }

          path.setAttribute("class", cls.trim());
          svg.appendChild(path);
        });
      }

      window.addEventListener("resize", () => {
        if (state) {
          drawLinks();
        }
      });

      fetchStatus();
      setInterval(fetchStatus, 1000);
    </script>
  </body>
</html>
"""


def _human_time(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def _build_nodes_status(
    family: str,
    sketch_name: str,
    profile_name: Optional[str] = None,
) -> Dict[str, Any]:
    boards_cfg, bh_cfg = get_bunnyhop_settings(family, sketch_name, profile_name)
    all_events = load_events()
    all_events = [e for e in all_events if e.get("sketch") == sketch_name]

    # Statut par board + events par board
    status_by_board: Dict[str, str] = {}
    events_by_board: Dict[str, List[Dict[str, Any]]] = {}

    last_ts_for_next: Optional[float] = None

    for ev in all_events:
        kind = ev.get("kind")
        payload = ev.get("payload", {})
        name = payload.get("board")
        ts = ev.get("ts")
        if name:
            # statut
            if kind == "flash_start":
                status_by_board[name] = "run"
            elif kind == "flash_ok":
                status_by_board[name] = "ok"
            elif kind == "flash_error":
                status_by_board[name] = "err"
            elif kind == "flash_skipped":
                status_by_board.setdefault(name, "idle")

            # log lisible
            if ts is None:
                continue
            if name not in events_by_board:
                events_by_board[name] = []
            if kind == "flash_start":
                msg = f"cycle {payload.get('cycle')}, step {payload.get('step')}"
            elif kind == "flash_ok":
                msg = "flash OK"
            elif kind == "flash_error":
                msg = f"erreur: {payload.get('error')}"
            elif kind == "flash_skipped":
                msg = "flash sauté (coupé par l'utilisateur)"
            else:
                msg = str(payload)[:200]

            events_by_board[name].append(
                {
                    "kind": kind,
                    "time": _human_time(ts),
                    "message": msg,
                }
            )

            # Pour le compte à rebours, on prend les derniers instants de flash_start / skipped
            if kind in ("flash_start", "flash_skipped"):
                if isinstance(ts, (int, float)):
                    if last_ts_for_next is None or ts > last_ts_for_next:
                        last_ts_for_next = ts

    # On limite le nombre de logs envoyés par board
    for name in list(events_by_board.keys()):
        events_by_board[name] = events_by_board[name][-40:]

    disabled = set(get_disabled_boards(sketch_name))

    boards: List[Dict[str, Any]] = []
    for b in boards_cfg:
        name = b.get("name", "?")
        fam = b.get("family", "?")
        method = b.get("method", "?")
        status = status_by_board.get(name, "idle")
        is_disabled = name in disabled
        link_type = "serial"
        if fam == "esp" and method == "ota":
            link_type = "esp"
        elif fam == "esp" and method == "serial":
            link_type = "serial"
        elif fam == "arduino":
            link_type = "serial"

        boards.append(
            {
                "name": name,
                "family": fam,
                "method": method,
                "status": status,
                "disabled": is_disabled,
                "link_type": link_type,
            }
        )

    every = bh_cfg.get("every", 10.0)
    # Calcul du prochain flash (approximation)
    next_in: Optional[float] = None
    if last_ts_for_next is not None and every and every > 0:
        delta = every - (time.time() - last_ts_for_next)
        if delta < 0:
            delta = 0.0
        next_in = round(delta, 1)

    return {
        "family": family,
        "sketch": sketch_name,
        "profile": profile_name,
        "mode": bh_cfg.get("mode", "sequential"),
        "every": every,
        "count": bh_cfg.get("count", None),
        "boards": boards,
        "board_events": events_by_board,
        "next_in": next_in,
        "generated_at": datetime.now().strftime("%H:%M:%S"),
    }


def run_webnodes(
    family: str,
    sketch_name: str,
    profile_name: Optional[str] = None,
    host: str = "127.0.0.1",
    port: int = 5050,
) -> None:
    """
    Lance une interface web "nodes" pour visualiser Bunnyhop, couper les flashes
    et voir les détails/événements d'un contrôleur sélectionné.
    """
    # static_folder="static" => megaupload/static/ (bunny_idle/jump.png)
    app = Flask(__name__, static_folder="static")

    @app.route("/")
    def index():
        return render_template_string(TEMPLATE)

    @app.route("/api/nodes")
    def api_nodes():
        return jsonify(_build_nodes_status(family, sketch_name, profile_name))

    @app.route("/api/toggle-board", methods=["POST"])
    def api_toggle_board():
        data = request.get_json(force=True, silent=True) or {}
        board = data.get("board")
        if not board:
            return jsonify({"ok": False, "error": "no board"}), 400
        disabled_now = set(get_disabled_boards(sketch_name))
        new_state = board not in disabled_now
        set_board_disabled(sketch_name, board, new_state)
        return jsonify({"ok": True, "board": board, "disabled": new_state})

    print(f"🌐 Web Nodes UI lancée sur http://{host}:{port}")
    print(f"   Sketch : {sketch_name} ({family})  Profil : {profile_name or '(actif)'}")
    print("   Clique sur un contrôleur pour couper / réactiver son flash et voir ses logs.")
    app.run(host=host, port=port, debug=False)

