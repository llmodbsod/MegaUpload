import subprocess
import sys
from pathlib import Path
from .paths import SKETCHES_ROOT


def run_cmd(cmd: list[str]) -> int:
    """Lance une commande système et affiche ce qui se passe."""
    print(f"\n[CMD] {' '.join(cmd)}\n")
    result = subprocess.run(cmd)
    return result.returncode


def flash_arduino(sketch_name: str, fqbn: str, port: str) -> None:
    """
    Compile + upload un sketch Arduino via arduino-cli.

    sketch_name : nom du dossier sous sketches/arduino/
    fqbn        : Fully Qualified Board Name (ex: arduino:avr:uno)
    port        : port série (ex: /dev/ttyACM0)
    """
    sketch_dir = SKETCHES_ROOT / "arduino" / sketch_name
    if not sketch_dir.is_dir():
        print(f"❌ Sketch Arduino '{sketch_name}' introuvable dans {sketch_dir}")
        sys.exit(1)

    print(f"➡️  Compilation du sketch '{sketch_name}' pour {fqbn}...")
    rc = run_cmd(["arduino-cli", "compile", "--fqbn", fqbn, str(sketch_dir)])
    if rc != 0:
        print("❌ Compilation échouée.")
        sys.exit(rc)

    print(f"➡️  Upload vers la carte sur le port {port}...")
    rc = run_cmd([
        "arduino-cli",
        "upload",
        "--fqbn", fqbn,
        "-p", port,
        str(sketch_dir),
    ])
    if rc != 0:
        print("❌ Upload échoué.")
        sys.exit(rc)

    print("✅ Flash Arduino terminé avec succès !")
