"""Atalho: `python main.py` abre a interface Streamlit no navegador."""
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def main() -> None:
    comando = [sys.executable, "-m", "streamlit", "run", str(RAIZ / "app.py")]
    ambiente = {**os.environ, "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"}
    try:
        subprocess.run(comando, cwd=RAIZ, env=ambiente, check=False)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
