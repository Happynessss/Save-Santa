import random
from types import SimpleNamespace

import assets
import pygame
import pytest
import storage
from collisions import check_collision, collect_gifts
from main import Game, reset_game, update_game
from objects import Background, Gift, Obstacle
from player import Player
from settings import GROUND_Y, HEIGHT, TARGET_GIFTS, WIDTH


@pytest.fixture
def display():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    yield screen
    pygame.quit()


def quiet_spawns(app):
    app.game.update(obstacle_timer=100000, gift_timer=100000)


def test_all_supplied_images_load(display):
    paths = list(assets.SPRITES.rglob("*.png"))
    assert len(paths) == 15
    for path in paths:
        image = assets.load_image(str(path), (40, 40))
        assert image.get_bounding_rect().width > 0


def test_player_full_jump_and_double_jump_prevention(display):
    player = Player()
    player.jump()
    first_velocity = player.velocity_y
    player.jump()
    assert player.velocity_y == first_velocity
    highest_bottom = GROUND_Y
    for _ in range(45):
        player.update()
        highest_bottom = min(highest_bottom, player.rect.bottom)
    assert 130 <= GROUND_Y - highest_bottom <= 135
    assert player.on_ground
    assert player.rect.bottom == GROUND_Y
    assert player.y == player.rect.y
    assert player.velocity_y == 0


def test_crouch_and_jump_preserve_feet(display):
    player = Player()
    player.crouch(True)
    assert player.rect.bottom == GROUND_Y
    assert player.rect.height == 34
    player.jump()
    assert not player.is_crouching
    assert player.rect.height == 64
    assert player.rect.bottom == GROUND_Y
    player.update()
    player.crouch(True)
    assert player.rect.height == 64
    assert not player.is_crouching


@pytest.mark.parametrize("kind", ["ice", "robot"])
def test_obstacles_hit_standing_player(display, kind):
    player = Player()
    obstacle = Obstacle(kind=kind, x=player.rect.x)
    assert check_collision(player, [obstacle])


def test_duck_avoids_flying_robot_but_not_ice(display):
    player = Player()
    player.crouch(True)
    assert not check_collision(player, [Obstacle(kind="robot", x=player.rect.x)])
    assert check_collision(player, [Obstacle(kind="ice", x=player.rect.x)])


def test_jump_over_moving_ice_in_real_loop(display):
    app = Game()
    app.restart()
    quiet_spawns(app)
    app.game["obstacles"].append(
        Obstacle(kind="ice", x=app.game["player"].rect.right + 60)
    )
    app.game["player"].jump()
    for _ in range(50):
        app.update()
        assert app.state == "play"
    assert app.game["player"].on_ground


def test_touch_duck_avoids_moving_robot(display):
    app = Game()
    app.restart()
    quiet_spawns(app)
    app.game["obstacles"].append(
        Obstacle(kind="robot", x=app.game["player"].rect.right + 60)
    )
    app.handle_event(pygame.event.Event(pygame.FINGERDOWN, x=0.08, y=0.91, finger_id=7))
    for _ in range(50):
        app.update()
        assert app.state == "play"
    app.handle_event(pygame.event.Event(pygame.FINGERUP, x=0.08, y=0.91, finger_id=7))
    app.update()
    assert not app.game["player"].is_crouching


def test_real_gifts_collected_once_and_lists_preserved(display):
    player = Player()
    gifts = [Gift(height=player.rect.y, x=player.rect.x, kind=i) for i in range(3)]
    original = gifts
    assert collect_gifts(player, gifts) == 3
    assert original is gifts and not gifts
    assert collect_gifts(player, gifts) == 0


@pytest.mark.parametrize("height", [GROUND_Y - 46, GROUND_Y - 114, GROUND_Y - 168])
def test_every_gift_height_is_reachable(display, height):
    player = Player()
    gift = Gift(height=height, x=player.rect.x)
    gifts = [gift]
    collected = collect_gifts(player, gifts)
    player.jump()
    for _ in range(40):
        player.update()
        collected += collect_gifts(player, gifts)
    assert collected == 1


def test_pause_and_focus_loss_freeze_and_resume(display):
    app = Game()
    app.restart()
    app.update()
    frame = app.game["frames"]
    position = app.background.x
    timers = app.game["obstacle_timer"], app.game["gift_timer"]
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_p))
    for _ in range(60):
        app.update()
    assert app.state == "pause"
    assert app.game["frames"] == frame
    assert app.background.x == position
    assert (app.game["obstacle_timer"], app.game["gift_timer"]) == timers
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    app.update()
    assert app.game["frames"] == frame + 1
    app.touches.add(7)
    app.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    assert app.state == "pause" and not app.touches


def test_mission_win_save_record_and_restart(display):
    app = Game()
    app.restart()
    quiet_spawns(app)
    player = app.game["player"]
    for i in range(TARGET_GIFTS):
        app.game["gifts"].append(Gift(height=player.rect.y, x=player.rect.x + 6))
        app.update()
        assert app.game["score"] == i + 1
    assert app.state == "win"
    assert storage.load_record() == TARGET_GIFTS
    frame = app.game["frames"]
    app.update()
    assert app.game["frames"] == frame
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert app.state == "play"
    assert app.game["score"] == 0
    assert app.best == TARGET_GIFTS
    assert not app.game["obstacles"] and not app.game["gifts"]


def test_collision_freezes_and_restart_restores_player(display):
    app = Game()
    app.restart()
    quiet_spawns(app)
    app.game["obstacles"].append(Obstacle(kind="ice", x=app.game["player"].rect.x + 6))
    app.update()
    assert app.state == "game_over" and app.game["player"].dead
    snapshot = app.game["frames"]
    app.update()
    assert app.game["frames"] == snapshot
    app.restart()
    assert not app.game["player"].dead
    assert app.game["frames"] == 0


@pytest.mark.parametrize("state", ["start", "play", "pause", "game_over", "win"])
def test_all_screens_draw_with_real_assets(display, state):
    app = Game()
    app.state = state
    app.draw(display, pygame.font.Font(None, 36))
    assert display.get_at((480, 150)) != display.get_at((0, HEIGHT - 1))


def test_record_missing_corrupt_and_roundtrip():
    assert storage.load_record() == 0
    storage.RECORD_FILE.write_text("bad json", encoding="utf-8")
    assert storage.load_record() == 0
    storage.save_record(8)
    assert storage.load_record() == 8
    assert not storage.RECORD_FILE.with_suffix(".tmp").exists()
    storage.RECORD_FILE.write_text('{"best": -7}', encoding="utf-8")
    assert storage.load_record() == 0


def test_record_unwritable_does_not_crash(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "RECORD_FILE", tmp_path / "missing" / "record.json")
    storage.save_record(8)
    assert storage.load_record() == 0


def test_browser_record_storage(monkeypatch):
    import platform

    values = {}
    local = SimpleNamespace(
        getItem=values.get, setItem=lambda key, value: values.update({key: value})
    )
    monkeypatch.setattr(storage.sys, "platform", "emscripten")
    monkeypatch.setattr(
        platform, "window", SimpleNamespace(localStorage=local), raising=False
    )
    assert storage.load_record() == 0
    storage.save_record(9)
    assert storage.load_record() == 9


def test_real_loop_stress(display):
    random.seed(402)
    app = Game()
    quiet = app.c
    quiet.check_collision = lambda *args: False
    game = reset_game(Player)
    background = Background()
    for frame in range(12000):
        if frame % 48 == 0:
            game["player"].jump()
        update_game(game, background, quiet)
        assert len(game["obstacles"]) <= 4
        assert len(game["gifts"]) <= 7
        assert all(
            not o.rect.colliderect(g.rect)
            for o in game["obstacles"]
            for g in game["gifts"]
        )
    assert game["speed"] == 9
    assert 0 <= background.x < WIDTH and 0 <= background.far_x < WIDTH
    assert assets.load_image.cache_info().currsize <= 96


def test_import_and_asset_paths_from_other_directory(display, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    Player().draw(display)
    Gift().draw(display)
    Obstacle().draw(display)
    Background().draw(display)


@pytest.mark.parametrize("seed", [0, 1, 4])
def test_mission_beatable_with_normal_spawns(display, seed):
    random.seed(seed)
    app = Game()
    app.restart()
    for _ in range(2000):
        player = app.game["player"]
        obstacles = app.game["obstacles"]
        robots = [
            o
            for o in obstacles
            if o.kind == "robot"
            and o.rect.right > player.rect.left
            and o.rect.left - player.rect.right < 200
        ]
        app.touches = {"autoplayer"} if robots else set()
        ice = any(
            o.kind == "ice" and 0 < o.rect.left - player.rect.right < 90
            for o in obstacles
        )
        high_gift = any(
            g.rect.y < player.rect.top and 0 < g.rect.left - player.rect.right < 100
            for g in app.game["gifts"]
        )
        if not robots and (ice or high_gift):
            player.jump()
        app.update()
        if app.state != "play":
            break
    assert app.state == "win"
    assert app.game["score"] == TARGET_GIFTS
