import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_web_package_contains_current_sources_and_all_sprites():
    source = ROOT / "winter_runner"
    expected = list(source.glob("*.py")) + list((source / "sprites").rglob("*.png"))
    with tarfile.open(ROOT / "web" / "winter_runner.tar.gz") as archive:
        names = archive.getnames()
        assert len(names) == len(expected)
        for path in expected:
            packed = archive.extractfile(
                "assets/" + path.relative_to(source).as_posix()
            )
            assert packed is not None, path
            actual, current = packed.read(), path.read_bytes()
            if path.suffix == ".py":
                actual = actual.replace(b"\r\n", b"\n")
                current = current.replace(b"\r\n", b"\n")
            assert actual == current, f"Rebuild web/: {path.name}"
        assert not any("record.json" in name for name in names)


def test_browser_shell_and_required_resources_exist():
    web = ROOT / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    assert "<title>Save Santa</title>" in html
    assert 'id="loading"' in html
    assert "browserfs.min.js" in html
    assert "can_close : 1" in html
    for name in (
        "shell.css",
        "shell.js",
        "favicon.png",
        "browserfs.min.js",
        "browserfs.LICENSE",
    ):
        assert (web / name).stat().st_size > 0
