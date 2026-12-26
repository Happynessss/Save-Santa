import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("url")
parser.add_argument("--screenshots", default="test-artifacts")
parser.add_argument(
    "--browser", default=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)
args = parser.parse_args()
output = Path(args.screenshots)
output.mkdir(parents=True, exist_ok=True)
errors = []


def run_python(page, source):
    prefix = "import asyncio, json, platform\n_app = next(t.get_coro().cr_frame.f_locals['app'] for t in asyncio.all_tasks(asyncio.get_event_loop()) if t.get_coro().__name__ == 'async_main')\n"
    page.evaluate("code => Module.PyRun_SimpleString(code)", prefix + source)


def state(page):
    run_python(
        page,
        "platform.window.__santa_probe = json.dumps(dict(state=_app.state, frames=_app.game['frames'], score=_app.game['score'], best=_app.best, ground=_app.game['player'].on_ground, crouch=_app.game['player'].is_crouching, bottom=_app.game['player'].rect.bottom))",
    )
    return page.evaluate("JSON.parse(window.__santa_probe)")


def load(page):
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(args.url, wait_until="domcontentloaded")
    page.wait_for_function("document.getElementById('loading').hidden", timeout=60000)
    assert page.title() == "Save Santa"
    assert state(page)["state"] == "start"


def click_game(page, x, y, touch=False):
    box = page.locator("#canvas").bounding_box()
    px, py = box["x"] + x * box["width"] / 960, box["y"] + y * box["height"] / 540
    if touch:
        page.touchscreen.tap(px, py)
    else:
        page.mouse.click(px, py)
    page.wait_for_timeout(100)


def no_spawns(page):
    run_python(
        page,
        "_app.game.update(obstacle_timer=100000, gift_timer=100000)\n_app.game['obstacles'].clear()\n_app.game['gifts'].clear()",
    )


with sync_playwright() as p:
    options = {"headless": True}
    if Path(args.browser).exists():
        options["executable_path"] = args.browser
    browser = p.chromium.launch(**options)
    context = browser.new_context(viewport={"width": 1100, "height": 760})
    page = context.new_page()
    load(page)
    page.locator("#fullscreen").click()
    page.wait_for_function("document.fullscreenElement !== null")
    page.locator("#fullscreen").click()
    page.wait_for_function("document.fullscreenElement === null")
    page.screenshot(path=str(output / "start.png"))
    page.keyboard.press("Enter")
    page.wait_for_timeout(80)
    assert state(page)["state"] == "play"
    no_spawns(page)
    page.keyboard.press("Space")
    page.wait_for_timeout(100)
    assert not state(page)["ground"]
    page.keyboard.press("p")
    page.wait_for_timeout(100)
    frozen = state(page)
    assert frozen["state"] == "pause"
    page.wait_for_timeout(300)
    assert state(page)["frames"] == frozen["frames"]
    page.screenshot(path=str(output / "pause.png"))
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    page.keyboard.down("ArrowDown")
    page.wait_for_timeout(100)
    assert state(page)["crouch"]
    page.keyboard.up("ArrowDown")
    page.wait_for_timeout(100)
    assert not state(page)["crouch"]
    page.evaluate("window.dispatchEvent(new Event('blur'))")
    page.wait_for_timeout(100)
    assert state(page)["state"] == "pause"
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)
    assert state(page)["state"] == "play"
    click_game(page, 914, 42)
    assert state(page)["state"] == "pause"
    click_game(page, 480, 347)
    assert state(page)["state"] == "play"
    page.screenshot(path=str(output / "play.png"))
    run_python(
        page,
        "from objects import Obstacle\n_app.game['obstacles'].append(Obstacle(kind='ice', x=_app.game['player'].rect.x+6))",
    )
    page.wait_for_timeout(100)
    assert state(page)["state"] == "game_over"
    page.screenshot(path=str(output / "game-over.png"))
    page.keyboard.press("Enter")
    page.wait_for_timeout(100)
    assert state(page)["score"] == 0 and state(page)["state"] == "play"
    no_spawns(page)
    for count in range(1, 13):
        run_python(
            page,
            "from objects import Gift\n_app.game['gifts'].append(Gift(height=_app.game['player'].rect.y, x=_app.game['player'].rect.x+6))",
        )
        page.wait_for_timeout(70)
        assert state(page)["score"] == count
    assert state(page)["state"] == "win"
    assert page.evaluate("localStorage.getItem('save-santa-best-v1')") == "12"
    page.screenshot(path=str(output / "win.png"))
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("document.getElementById('loading').hidden", timeout=60000)
    assert state(page)["best"] == 12
    context.close()

    mobile = browser.new_context(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
        device_scale_factor=1,
    )
    phone = mobile.new_page()
    load(phone)
    phone.screenshot(path=str(output / "mobile-start.png"))
    click_game(phone, 480, 373, touch=True)
    assert state(phone)["state"] == "play"
    no_spawns(phone)
    click_game(phone, 880, 490, touch=True)
    assert not state(phone)["ground"]
    phone.wait_for_timeout(800)
    box = phone.locator("#canvas").bounding_box()
    cdp = mobile.new_cdp_session(phone)
    cdp.send(
        "Input.dispatchTouchEvent",
        {
            "type": "touchStart",
            "touchPoints": [
                {
                    "x": box["x"] + 80 * box["width"] / 960,
                    "y": box["y"] + 490 * box["height"] / 540,
                }
            ],
        },
    )
    phone.wait_for_timeout(100)
    assert state(phone)["crouch"]
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    phone.wait_for_timeout(100)
    assert not state(phone)["crouch"]
    phone.screenshot(path=str(output / "mobile-play.png"))
    phone.set_viewport_size({"width": 844, "height": 390})
    phone.wait_for_timeout(300)
    box = phone.locator("#canvas").bounding_box()
    assert box["width"] <= 845 and box["height"] <= 391
    assert box["x"] >= -1 and box["y"] >= -1
    phone.screenshot(path=str(output / "mobile-landscape.png"))
    mobile.close()
    browser.close()

assert not errors, errors
report = {
    "url": args.url,
    "result": "passed",
    "checks": [
        "keyboard start/jump/crouch",
        "pause/freeze/resume",
        "mouse pause",
        "real collision/game over",
        "restart",
        "12 real gifts/win",
        "localStorage persistence after reload",
        "mobile start/jump/hold duck/release",
        "portrait and landscape",
        "no browser console errors",
    ],
}
(output / "report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
