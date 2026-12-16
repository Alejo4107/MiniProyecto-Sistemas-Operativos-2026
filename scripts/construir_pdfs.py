import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    engine = shutil.which("pandoc")
    if not engine:
        print("pandoc no está instalado; exporte los Markdown desde un procesador compatible con PDF.")
        return

    for source in (ROOT / "docs").glob("*.md"):
        output = source.with_suffix(".pdf")
        subprocess.run(
            [engine, str(source), "-o", str(output)],
            cwd=ROOT,
            check=False,
        )
        print(output if output.exists() else f"No se pudo generar {output}")


if __name__ == "__main__":
    main()
