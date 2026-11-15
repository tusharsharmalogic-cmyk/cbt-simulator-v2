"""Flask entry point.

Chalane ke liye:
    python app.py              # http://127.0.0.1:8080
    python app.py 3000         # custom port
    python app.py --host 0.0.0.0
    python app.py --no-browser # browser auto-open band karo
"""
import argparse
import shutil
import subprocess
import threading
import webbrowser

from flask import Flask, jsonify, render_template

import config
from core.routes_attempt import bp as attempts_bp
from core.routes_progress import bp as progress_bp
from core.routes_prompt import bp as prompt_bp
from core.routes_schedule import bp as schedule_bp
from core.routes_settings import bp as settings_bp
from core.routes_templates import bp as templates_bp
from core.routes_testtpl import bp as testtpl_bp
from core.routes_tests import bp as tests_bp


def create_app():
    config.ensure_dirs()
    app = Flask(__name__, static_folder="static", template_folder="templates")
    # Dev: static files ko browser cache na kare (CSS/JS changes turant dikhein)
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    app.json.sort_keys = False      # subjects ka user wala order (Physics, Chem, ...) bana rahe
    app.json.ensure_ascii = False   # Hindi/unicode as-is

    app.register_blueprint(tests_bp)
    app.register_blueprint(templates_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(attempts_bp)
    app.register_blueprint(progress_bp)
    app.register_blueprint(prompt_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(testtpl_bp)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/health")
    def health():
        return jsonify(ok=True)

    return app


def _open_url(url):
    """URL ko phone ke *default* browser me kholta hai.

    Termux me ``webbrowser.open`` kaam nahi karta (koi GUI browser register
    nahi hota), isliye ``termux-open-url`` try karte hain — woh Android ke
    default browser intent ko respect karta hai (jo bhi default set hai,
    wahi khulega). Baaki environments me ``xdg-open`` aur aakhir me
    ``webbrowser`` fallback.
    """
    # 1) Termux — Android default browser (user ka Firefox etc.)
    tu = shutil.which("termux-open-url")
    if tu:
        try:
            subprocess.Popen([tu, url],
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass

    # 2) Linux desktop — default browser
    xdg = shutil.which("xdg-open")
    if xdg:
        try:
            subprocess.Popen([xdg, url],
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass

    # 3) Fallback — Python ka webbrowser module
    try:
        webbrowser.open(url)
    except Exception:
        pass  # headless / no-browser environment


def _open_browser_later(url, delay=1.0):
    """Server start hone ke thoda baad default browser me URL kholta hai.

    Alag thread me isliye ki Flask.run() blocking hai.
    """
    def _open():
        _open_url(url)

    t = threading.Timer(delay, _open)
    t.daemon = True
    t.start()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("port", nargs="?", type=int, default=config.PORT)
    ap.add_argument("--host", default=config.HOST)
    ap.add_argument("--no-browser", action="store_true",
                    help="server start hote hi browser auto-open mat karo")
    args = ap.parse_args()

    # 0.0.0.0 pe bind ho rahe ho tab bhi browser 127.0.0.1 pe hi kholte hain —
    # woh local machine ka apna loopback hai, isliye chalta hai.
    browse_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{browse_host}:{args.port}"

    if not args.no_browser:
        _open_browser_later(url)

    create_app().run(host=args.host, port=args.port, debug=False)