import csv
import sys
from pathlib import Path


def summarize_vmstat(path):
    lines = [line.split() for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    values = []
    for fields in lines:
        if len(fields) >= 17:
            try:
                values.append({
                    "r": int(fields[1]),
                    "free_kb": int(fields[4]),
                    "us": int(fields[12]),
                    "sy": int(fields[13]),
                    "id": int(fields[14]),
                    "wa": int(fields[16]),
                })
            except (ValueError, IndexError):
                pass
    return values


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Uso: python scripts/resumen_metricas.py <directorio>")
    directory = Path(sys.argv[1])
    vmstat = directory / "vmstat.txt"
    if not vmstat.exists():
        raise SystemExit(f"No existe {vmstat}")

    values = summarize_vmstat(vmstat)
    print("# Resumen de vmstat")
    print("| Metrica | Minimo | Maximo | Promedio |")
    print("|---|---:|---:|---:|")
    for key in ("r", "free_kb", "us", "sy", "id", "wa"):
        items = [row[key] for row in values]
        if items:
            print(f"| {key} | {min(items)} | {max(items)} | {sum(items)/len(items):.1f} |")


if __name__ == "__main__":
    main()
