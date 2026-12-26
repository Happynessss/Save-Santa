import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "winter_runner"
WEB = ROOT / "web"

subprocess.run(
    [
        sys.executable,
        "-m",
        "pygbag",
        "--build",
        "--no_opt",
        "--title",
        "Save Santa",
        "--width",
        "960",
        "--height",
        "540",
        "--ume_block",
        "0",
        "--can_close",
        "1",
        str(SOURCE),
    ],
    cwd=ROOT,
    check=True,
)
WEB.mkdir(exist_ok=True)
for name in ("index.html", "winter_runner.apk", "winter_runner.tar.gz"):
    shutil.copy2(SOURCE / "build" / "web" / name, WEB / name)
shutil.copy2(
    next((SOURCE / "sprites" / "player").glob("*(4).png")), WEB / "favicon.png"
)
index = (WEB / "index.html").read_text(encoding="utf-8")
index = index.replace('style.background = "#7f7f7f"', 'style.background = "#14122a"')
index = index.replace(
    "https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js", "browserfs.min.js"
)
index = index.replace(
    '<meta charset="UTF-8">',
    '<meta charset="UTF-8">\n<meta name="description" content="Save Santa: collect 12 gifts, jump over ice and duck under robots. A free winter arcade game made with Python and Pygame.">\n<link rel="stylesheet" href="shell.css">',
)
index = index.replace(
    "<body>",
    '<body>\n<header class="site-header"><strong>SAVE SANTA<span> WINTER ARCADE</span></strong><button id="fullscreen" aria-label="Полный экран">⛶ Полный экран</button></header>\n<div id="loading" role="status"><strong>Save Santa</strong><span>Загружаем снежный мир…</span><small>Первый запуск может занять до минуты.</small></div>',
)
index = index.replace(
    "</body>",
    '<footer class="site-footer">Прыжок: Space / ↑ · Присесть: ↓ / S · Пауза: P<br>На телефоне: нажмите JUMP или удерживайте DUCK.</footer><script src="shell.js"></script></body>',
)
(WEB / "index.html").write_text(index, encoding="utf-8")
for name in ("shell.css", "shell.js"):
    shutil.copy2(ROOT / "tools" / name, WEB / name)
cache = SOURCE / "build" / "web-cache" / "browserfs.min.js"
if not cache.exists():
    with urllib.request.urlopen(
        "https://cdn.jsdelivr.net/npm/browserfs@1.4.3/dist/browserfs.min.js", timeout=30
    ) as response:
        cache.write_bytes(response.read())
shutil.copy2(cache, WEB / "browserfs.min.js")
license_path = WEB / "browserfs.LICENSE"
if not license_path.exists():
    with urllib.request.urlopen(
        "https://cdn.jsdelivr.net/npm/browserfs@1.4.3/LICENSE", timeout=30
    ) as response:
        license_path.write_bytes(response.read())
print("Save Santa browser build ready in web/")
