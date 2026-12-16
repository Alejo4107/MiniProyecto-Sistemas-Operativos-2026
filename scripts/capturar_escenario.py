import argparse
import datetime as dt
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "evidencias" / "registros"


def run(command, timeout=20):
    try:
        return subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        ).stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def capture(cmd, path):
    path.write_text(run(cmd), encoding="utf-8")


def read_env():
    values = {}
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


def main():
    parser = argparse.ArgumentParser(description="Captura metricas reales de un escenario")
    parser.add_argument("escenario", choices=["reposo", "web", "notebook", "simultaneo", "optimizado", "recuperacion"])
    parser.add_argument("--duracion", type=int, default=60)
    args = parser.parse_args()

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    output = OUTPUT_ROOT / f"{args.escenario}_{stamp}"
    output.mkdir(parents=True, exist_ok=False)

    docker_ps = run(["docker", "compose", "ps"], 30)
    docker_version = run(["docker", "version"], 30)
    compose_version = run(["docker", "compose", "version"], 30)
    distro = run(["bash", "-lc", "cat /etc/os-release"], 30)
    (output / "entorno.txt").write_text(
        f"Fecha: {dt.datetime.now().isoformat(timespec='seconds')}\n"
        f"Docker compose:\n{docker_ps}\n\n"
        f"Docker version:\n{docker_version}\n\n"
        f"Compose version:\n{compose_version}\n\n"
        f"Distribucion:\n{distro}\n",
        encoding="utf-8",
    )

    capture(["vmstat", "2", str(max(1, args.duracion // 2))], output / "vmstat.txt")
    capture(["iostat", "-xz", "2", str(max(1, args.duracion // 2))], output / "iostat.txt")
    capture(["docker", "stats", "--no-stream"], output / "docker_stats.txt")

    start = time.monotonic()
    rows = ["timestamp,latencia_ms,payload"]
    while time.monotonic() - start < args.duracion:
        stamp_now = dt.datetime.now().isoformat(timespec="seconds")
        curl = shutil.which("curl")
        if curl:
            try:
                result = subprocess.run(
                    [curl, "-sS", "-w", "\n%{time_total}", "http://localhost:3001/api/metrics"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                parts = result.stdout.rsplit("\n", 1)
                payload = parts[0].replace(",", " ") if parts else ""
                latency = ""
                if len(parts) == 2:
                    latency = str(round(float(parts[1]) * 1000, 3))
            except (ValueError, subprocess.TimeoutExpired):
                payload = ""
                latency = ""
            rows.append(f"{stamp_now},{latency},{payload}")
        time.sleep(1)

    (output / "latencia.csv").write_text("\n".join(rows), encoding="utf-8")

    env = read_env()
    postgres_user = env.get("POSTGRES_USER", "admin")
    postgres_db = env.get("POSTGRES_DB", "estres_db")
    postgres = run([
        "docker", "exec", "estres_postgres", "psql",
        "-U", postgres_user, "-d", postgres_db, "-c",
        "SELECT pid,state,wait_event_type,now()-query_start AS duration,left(query,200) FROM pg_stat_activity WHERE datname=current_database() ORDER BY duration DESC;",
    ])
    (output / "pg_activity.txt").write_text(postgres, encoding="utf-8")
    locks = run([
        "docker", "exec", "estres_postgres", "psql",
        "-U", postgres_user, "-d", postgres_db, "-c",
        "SELECT pid,relation::regclass,mode,granted FROM pg_locks WHERE NOT granted;",
    ])
    (output / "pg_locks.txt").write_text(locks, encoding="utf-8")

    print(output)


if __name__ == "__main__":
    main()
