import subprocess
import sys
from typing import Optional
from .paths import SKETCHES_ROOT


def run_cmd(cmd: list[str]) -> int:
    """Lance une commande système et affiche ce qui se passe."""
    print(f"\n[CMD] {' '.join(cmd)}\n")
    result = subprocess.run(cmd)
    return result.returncode


def flash_esp_serial(sketch_name: str, chip: str, port: str,
                     baud: int = 460800, address: str = "0x1000") -> None:
    """
    Flash ESP (ESP32/ESP8266) en série avec esptool.

    sketch_name : nom du dossier sous sketches/esp/
    chip        : 'esp32' ou 'esp8266'
    port        : /dev/ttyUSB0, /dev/ttyACM0, ...
    baud        : débit (par défaut 460800)
    address     : adresse de flash (par défaut 0x1000, dépend de ton firmware)
    """
    bin_path = SKETCHES_ROOT / "esp" / sketch_name / "firmware.bin"
    if not bin_path.is_file():
        print(f"❌ Firmware ESP introuvable : {bin_path}")
        sys.exit(1)

    print(f"➡️  Flash ESP en série ({chip}) sur {port}...")
    rc = run_cmd([
        "esptool",
        "--chip", chip,
        "--port", port,
        "--baud", str(baud),
        "write-flash",
        "-z",
        address,
        str(bin_path),
    ])
    if rc != 0:
        print("❌ Flash ESP série échoué.")
        sys.exit(rc)

    print("✅ Flash ESP série terminé avec succès !")


def flash_esp_ota(sketch_name: str, host: str, port: int = 8266,
                  password: Optional[str] = None) -> None:
    """
    Flash ESP via OTA avec espota.py.

    sketch_name : nom du dossier sous sketches/esp/
    host        : IP ou hostname du module (ex: 192.168.1.42)
    port        : port OTA (par défaut 8266)
    password    : mot de passe OTA si configuré (sinon None)
    """
    bin_path = SKETCHES_ROOT / "esp" / sketch_name / "firmware.bin"
    if not bin_path.is_file():
        print(f"❌ Firmware ESP introuvable : {bin_path}")
        sys.exit(1)

    cmd = ["python3", "espota.py", "-i", host, "-p", str(port), "-f", str(bin_path)]
    if password:
        cmd.extend(["--auth", password])

    print(f"➡️  Flash ESP OTA vers {host}:{port} ...")
    rc = run_cmd(cmd)
    if rc != 0:
        print("❌ Flash ESP OTA échoué.")
        sys.exit(rc)

    print("✅ Flash ESP OTA terminé avec succès !")
