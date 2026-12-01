"""python -m danyel  (abre o painel neste computador)"""
import sys
import webbrowser

from . import config
from .web import criar_app

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    app = criar_app()
    print(f"Danyel: http://127.0.0.1:{config.PORTA}  (feche esta janela para parar)")
    if "--sem-navegador" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{config.PORTA}")
    app.run(host="127.0.0.1", port=config.PORTA, debug=False, threaded=True)
