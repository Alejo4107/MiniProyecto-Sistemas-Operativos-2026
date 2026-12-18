import argparse
import datetime as dt
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidencias" / "registros"


def run(command, timeout=20):
    try:
        return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout).stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def sample(output, name):
    folder = output / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "docker_stats.txt").write_text(run(["docker", "stats", "--no-stream"]), encoding="utf-8")
    (folder / "vmstat.txt").write_text(run(["vmstat", "2", "10"]), encoding="utf-8")
    (folder / "docker_ps.txt").write_text(run(["docker", "ps", "--format", "table {{.Names}}\\t{{.Status}}\\t{{.Ports}}"]), encoding="utf-8")


def apply_change(measure):
    if measure == "cpus":
        return run(["docker", "update", "--cpus", "1.0", "estres_jupyter"])
    if measure == "memoria":
        return run(["docker", "update", "--memory", "3g", "estres_jupyter"])
    if measure == "renice":
        output = run(["docker", "top", "estres_jupyter", "-eo", "pid,comm"])
        for line in output.splitlines():
           if "jupyter-lab" in line:
               pid = line.split()[0]
               if pid.isdigit():
                   return run(["renice", "-n", "10", "-p", pid])
        raise SystemExit("No se encontro el proceso jupyter-lab")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--medida", choices=["cpus", "memoria", "renice"], required=True)
    parser.add_argument("--ventana", type=int, default=60)
    args = parser.parse_args()

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    output = OUT / f"optimizado_{stamp}"
    output.mkdir(parents=True, exist_ok=False)
    sample(output, "antes")
    time.sleep(args.ventana)

    result = apply_change(args.medida)
    (output / "accion.txt").write_text(
        f"Medida: {args.medida}\nResultado:\n{result}\n",
        encoding="utf-8",
    )
    sample(output, "despues")

    (output / "comparacion.md").write_text(
        "# Comparacion antes/despues\n\n"
        "Compare `antes/docker_stats.txt` y `despues/docker_stats.txt`, "
        "junto con las ventanas `vmstat.txt`.\n",
        encoding="utf-8",
    )
    print(output)


if __name__ == "__main__":
    main()
