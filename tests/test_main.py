"""Integration tests use real pygame.Rect/SDL and teammate contract doubles."""

import importlib.util
import os
import random
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame
import pytest

SOURCE = Path(__file__).resolve().parents[1] / "winter_runner"
sys.path.insert(0, str(SOURCE))
spec = importlib.util.spec_from_file_location("runner_main", SOURCE / "main.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class Actor:
    def __init__(self, x=960, y=450):
        self.rect = pygame.Rect(x, y, 40, 40)
        self.updates = 0
        self.jumps = 0

    def update(self):
        self.updates += 1
        self.rect.x -= 6

    def jump(self):
        self.jumps += 1

    def draw(self, screen):
        pygame.draw.rect(screen, (255, 255, 255), self.rect)


class Background:
    def __init__(self):
        self.updates = 0

    def update(self):
        self.updates += 1

    def draw(self, screen):
        screen.fill((20, 40, 80))


@pytest.fixture
def components():
    return SimpleNamespace(
        WIDTH=960,
        HEIGHT=540,
        FPS=60,
        Player=lambda: Actor(100),
        Obstacle=Actor,
        Gift=lambda: Actor(y=350),
        Background=Background,
        collect_gifts=lambda player, gifts: 0,
        check_collision=lambda player, obstacles: False,
        draw_score=lambda *args: None,
        draw_start_screen=lambda *args: None,
        draw_game_over=lambda *args: None,
    )


def test_reset_is_independent():
    first = runner.reset_game(Actor)
    first["score"] = 9
    first["obstacles"].append(Actor())
    second = runner.reset_game(Actor)
    assert second["score"] == 0
    assert second["obstacles"] == second["gifts"] == []
    assert first["player"] is not second["player"]
    assert first["gifts"] is not second["gifts"]
    assert 90 <= second["obstacle_timer"] <= 150
    assert 45 <= second["gift_timer"] <= 100


@pytest.mark.parametrize("timer", [1, 0, -10])
def test_expired_timer_spawns_and_resets(timer):
    game = runner.reset_game(Actor)
    game.update(obstacle_timer=timer, gift_timer=20)
    runner.update_spawns(game, Actor, Actor, random.Random(1))
    assert len(game["obstacles"]) == 1
    assert not game["gifts"]
    assert 90 <= game["obstacle_timer"] <= 150
    assert game["gift_timer"] == 19


@pytest.mark.parametrize(
    "existing,new,timer",
    [
        ("obstacles", "gifts", "gift_timer"),
        ("gifts", "obstacles", "obstacle_timer"),
        ("obstacles", "obstacles", "obstacle_timer"),
        ("gifts", "gifts", "gift_timer"),
    ],
)
def test_overlapping_candidates_are_skipped(existing, new, timer):
    game = runner.reset_game(Actor)
    game[existing].append(Actor())
    old_count = len(game[new])
    game[timer] = 1
    runner.update_spawns(game, Actor, Actor)
    assert len(game[new]) == old_count
    assert game[timer] > 1


def test_simultaneous_spawn_does_not_overlap():
    game = runner.reset_game(Actor)
    game.update(obstacle_timer=1, gift_timer=1)
    runner.update_spawns(game, Actor, Actor)
    assert len(game["obstacles"]) == 1
    assert game["gifts"] == []


def test_separated_candidates_both_spawn():
    game = runner.reset_game(Actor)
    game.update(obstacle_timer=1, gift_timer=1)
    runner.update_spawns(game, Actor, lambda: Actor(x=1120, y=350))
    assert len(game["obstacles"]) == len(game["gifts"]) == 1


def test_update_cleanup_scoring_and_collision(components):
    game = runner.reset_game(components.Player)
    expired = Actor(-35)  # right=5 before update, -1 afterwards
    visible = Actor(10)
    game["obstacles"][:] = [expired, visible]
    original_list = game["obstacles"]
    gift = Actor()
    game["gifts"].append(gift)
    background = Background()

    def collect(player, gifts):
        assert player is game["player"]
        gifts.clear()
        return 3

    components.collect_gifts = collect
    components.check_collision = lambda p, obs: obs == [visible]
    assert runner.update_game(game, background, components)
    assert background.updates == game["player"].updates == 1
    assert expired.updates == visible.updates == gift.updates == 1
    assert original_list is game["obstacles"]
    assert game["obstacles"] == [visible]
    assert not game["gifts"]
    assert game["score"] == 3


def test_draw_order(components):
    calls = []
    actor = lambda name: SimpleNamespace(draw=lambda screen: calls.append(name))
    game = {
        "player": actor("player"),
        "gifts": [actor("gift")],
        "obstacles": [actor("obstacle")],
        "score": 7,
    }
    components.draw_score = lambda s, f, n: calls.append(("score", n))
    runner.draw_game(None, None, game, actor("background"), components)
    assert calls == ["background", "gift", "obstacle", "player", ("score", 7)]


def install_modules(monkeypatch, components):
    for name, exports in {
        "settings": ("WIDTH", "HEIGHT", "FPS"),
        "player": ("Player",),
        "objects": ("Obstacle", "Gift", "Background"),
        "collisions": ("check_collision", "collect_gifts"),
        "ui": ("draw_score", "draw_start_screen", "draw_game_over"),
    }.items():
        module = SimpleNamespace(**{key: getattr(components, key) for key in exports})
        monkeypatch.setitem(sys.modules, name, module)


def test_public_helpers_use_team_modules(monkeypatch, components):
    components.Gift = lambda: Actor(x=1120, y=350)
    install_modules(monkeypatch, components)
    loaded = runner.load_components()
    assert loaded.WIDTH == 960
    game = runner.reset_game()
    game.update(obstacle_timer=1, gift_timer=1)
    runner.update_spawns(game)
    assert len(game["obstacles"]) == len(game["gifts"]) == 1


def test_missing_exports_reported_together(monkeypatch, components):
    install_modules(monkeypatch, components)
    monkeypatch.delattr(sys.modules["player"], "Player")
    monkeypatch.delattr(sys.modules["settings"], "WIDTH")
    with pytest.raises(RuntimeError) as error:
        runner.load_components()
    assert "player.Player" in str(error.value)
    assert "settings.WIDTH" in str(error.value)


@pytest.mark.parametrize("value", [0, -1, 60.0, True, None])
def test_invalid_settings(monkeypatch, components, value):
    install_modules(monkeypatch, components)
    sys.modules["settings"].FPS = value
    with pytest.raises(RuntimeError, match="positive integer"):
        runner.load_components()


def test_invalid_callable(monkeypatch, components):
    install_modules(monkeypatch, components)
    sys.modules["player"].Player = None
    with pytest.raises(TypeError, match="Player must be callable"):
        runner.load_components()


def run_frames(monkeypatch, components, frames):
    monkeypatch.setattr(runner, "load_components", lambda: components)
    batches = iter(frames)
    monkeypatch.setattr(pygame.event, "get", lambda: next(batches))
    # Avoid wall-clock delays while retaining real SDL window/font/drawing calls.
    monkeypatch.setattr(
        pygame.time, "Clock", lambda: SimpleNamespace(tick=lambda fps: None)
    )
    return runner.main()


def key(code):
    return pygame.event.Event(pygame.KEYDOWN, key=code)


@pytest.mark.parametrize(
    "activate",
    [
        key(pygame.K_RETURN),
        key(pygame.K_KP_ENTER),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(480, 360)),
    ],
)
def test_start_jump_collision_freeze_restart_exit(monkeypatch, components, activate):
    players, backgrounds, screens, updates = [], [], [], []

    def player_factory():
        player = Actor(100)
        players.append(player)
        return player

    def background_factory():
        background = Background()
        backgrounds.append(background)
        return background

    def collision(player, obstacles):
        updates.append(player)
        return len(updates) == 1

    components.Player = player_factory
    components.Background = background_factory
    components.collect_gifts = lambda p, g: 2
    components.check_collision = collision
    components.draw_start_screen = lambda *args: screens.append("start")
    components.draw_game_over = lambda s, f, n, b: screens.append(("over", n))
    components.draw_score = lambda s, f, n: screens.append(("score", n))
    frames = [
        [],
        [activate, key(pygame.K_SPACE)],
        [],
        [activate],
        [key(pygame.K_ESCAPE)],
    ]
    assert run_frames(monkeypatch, components, frames) == 0
    assert len(players) == len(backgrounds) == 3
    assert [p.updates for p in players] == [0, 1, 1]
    assert [p.jumps for p in players] == [0, 1, 0]
    assert [b.updates for b in backgrounds] == [0, 1, 1]
    assert screens.count(("over", 2)) == 2
    assert screens.count(("score", 2)) == 3  # restart resets score
    assert screens.count("start") == 1
    assert not pygame.get_init()


def test_nonactivation_and_quit_skip_simulation(monkeypatch, components):
    player = Actor()
    components.Player = lambda: player
    frames = [
        [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(480, 360))],
        [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(0, 0))],
        [key(pygame.K_SPACE)],
        [pygame.event.Event(pygame.QUIT)],
    ]
    run_frames(monkeypatch, components, frames)
    assert player.updates == player.jumps == 0
    assert not pygame.get_init()


def test_cleanup_on_component_exception(monkeypatch, components):
    def fail(*args):
        raise ValueError("draw failed")

    components.draw_start_screen = fail
    with pytest.raises(ValueError, match="draw failed"):
        run_frames(monkeypatch, components, [[]])
    assert not pygame.get_init()


def test_optional_crouch(monkeypatch, components):
    states = []
    player = Actor()
    player.crouch = states.append
    components.Player = lambda: player
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: {pygame.K_DOWN: True})
    run_frames(
        monkeypatch, components, [[key(pygame.K_RETURN)], [key(pygame.K_ESCAPE)]]
    )
    assert states == [True]


def test_long_run_keeps_object_lists_bounded(components):
    rng = random.Random(42)
    game = runner.reset_game(components.Player)
    for _ in range(20000):
        for name in ("obstacles", "gifts"):
            for obj in game[name]:
                obj.update()
            game[name][:] = [obj for obj in game[name] if obj.rect.right > 0]
        runner.update_spawns(game, components.Obstacle, components.Gift, rng)
        assert len(game["obstacles"]) <= 3
        assert len(game["gifts"]) <= 5
        assert all(
            not o.rect.colliderect(g.rect)
            for o in game["obstacles"]
            for g in game["gifts"]
        )


def test_real_settings_with_main_window(monkeypatch, components):
    settings_spec = importlib.util.spec_from_file_location(
        "runner_settings", SOURCE / "settings.py"
    )
    settings = importlib.util.module_from_spec(settings_spec)
    settings_spec.loader.exec_module(settings)
    install_modules(monkeypatch, components)
    monkeypatch.setitem(sys.modules, "settings", settings)
    loaded = runner.load_components()
    sizes = []
    loaded.draw_score = lambda screen, font, score: sizes.append(screen.get_size())
    run_frames(monkeypatch, loaded, [[], [pygame.event.Event(pygame.QUIT)]])
    assert sizes == [(settings.WIDTH, settings.HEIGHT)]
    assert not pygame.get_init()
