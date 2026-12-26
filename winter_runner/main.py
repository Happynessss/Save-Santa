import asyncio
import importlib
import random
import sys
from types import SimpleNamespace

import pygame
from settings import (
    GAME_SPEED,
    GIFT_INTERVAL,
    MAX_GAME_SPEED,
    MIN_GIFT_OBSTACLE_GAP,
    MIN_OBSTACLE_GAP,
    OBSTACLE_INTERVAL,
    TARGET_GIFTS,
    TITLE,
)
from storage import load_record, save_record


def load_components():
    required = {
        "settings": ("WIDTH", "HEIGHT", "FPS"),
        "player": ("Player",),
        "objects": ("Obstacle", "Gift", "Background"),
        "collisions": ("check_collision", "collect_gifts"),
        "ui": ("draw_score", "draw_start_screen", "draw_game_over"),
    }
    exports, missing = {}, []
    for module_name, names in required.items():
        module = importlib.import_module(module_name)
        for name in names:
            if not hasattr(module, name):
                missing.append(f"{module_name}.{name}")
            else:
                exports[name] = getattr(module, name)
        if module_name == "ui":
            for name in (
                "draw_hud",
                "draw_pause",
                "draw_win",
                "PAUSE_RECT",
                "JUMP_RECT",
                "CROUCH_RECT",
            ):
                if hasattr(module, name):
                    exports[name] = getattr(module, name)
    if missing:
        raise RuntimeError("Missing components: " + ", ".join(missing))
    for name in ("WIDTH", "HEIGHT", "FPS"):
        value = exports[name]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise RuntimeError(f"settings.{name} must be a positive integer")
    for name in (
        "Player",
        "Obstacle",
        "Gift",
        "Background",
        "check_collision",
        "collect_gifts",
        "draw_score",
        "draw_start_screen",
        "draw_game_over",
    ):
        if not callable(exports[name]):
            raise TypeError(f"{name} must be callable")
    return SimpleNamespace(**exports)


def reset_game(player_factory=None):
    if player_factory is None:
        from player import Player

        player_factory = Player
    return {
        "player": player_factory(),
        "obstacles": [],
        "gifts": [],
        "score": 0,
        "obstacle_timer": random.randint(*OBSTACLE_INTERVAL),
        "gift_timer": random.randint(*GIFT_INTERVAL),
        "frames": 0,
        "distance": 0.0,
        "speed": GAME_SPEED,
        "notice": 0,
    }


def update_spawns(game, obstacle_factory=None, gift_factory=None, rng=None):
    if obstacle_factory is None or gift_factory is None:
        from objects import Gift, Obstacle

        obstacle_factory = obstacle_factory or Obstacle
        gift_factory = gift_factory or Gift
    rng = random if rng is None else rng
    for timer, own, other, factory, interval in (
        ("obstacle_timer", "obstacles", "gifts", obstacle_factory, OBSTACLE_INTERVAL),
        ("gift_timer", "gifts", "obstacles", gift_factory, GIFT_INTERVAL),
    ):
        game[timer] -= 1
        if game[timer] <= 0:
            candidate = factory()
            blocked = any(
                candidate.rect.colliderect(obj.rect) for obj in game[own] + game[other]
            )
            blocked |= any(
                abs(candidate.rect.centerx - obj.rect.centerx) < MIN_GIFT_OBSTACLE_GAP
                for obj in game[other]
            )
            if own == "obstacles":
                blocked |= any(
                    candidate.rect.left - obj.rect.right < MIN_OBSTACLE_GAP
                    for obj in game[own]
                )
            if not blocked:
                if hasattr(candidate, "speed"):
                    candidate.speed = game.get("speed", GAME_SPEED)
                game[own].append(candidate)
            game[timer] = rng.randint(*interval)


def update_game(game, background, components):
    game["frames"] += 1
    game["speed"] = min(MAX_GAME_SPEED, GAME_SPEED + game["frames"] / 1800)
    game["distance"] += game["speed"] / 30
    game["notice"] = max(0, game["notice"] - 1)
    if hasattr(background, "world_speed"):
        background.world_speed = game["speed"]
    background.update()
    game["player"].update()
    for name in ("obstacles", "gifts"):
        for obj in game[name]:
            if hasattr(obj, "speed"):
                obj.speed = game["speed"]
            obj.update()
        game[name][:] = [obj for obj in game[name] if obj.rect.right > 0]
    update_spawns(game, components.Obstacle, components.Gift)
    collected = components.collect_gifts(game["player"], game["gifts"])
    game["score"] += collected
    if collected:
        game["notice"] = 40
    return components.check_collision(game["player"], game["obstacles"])


def draw_game(screen, font, game, background, components):
    background.draw(screen)
    for name in ("gifts", "obstacles"):
        for obj in game[name]:
            obj.draw(screen)
    game["player"].draw(screen)
    components.draw_score(screen, font, game["score"])


class Game:
    def __init__(self, components=None):
        self.c = load_components() if components is None else components
        self.best = load_record()
        self.state = "start"
        self.running = True
        self.button = pygame.Rect(360, 343, 240, 60)
        self.touches = set()
        self.game = reset_game(self.c.Player)
        self.background = self.c.Background()

    def restart(self):
        self.game = reset_game(self.c.Player)
        self.background = self.c.Background()
        self.touches.clear()
        self.state = "play"

    def toggle_pause(self):
        if self.state in ("play", "pause"):
            self.state = "pause" if self.state == "play" else "play"
            self.touches.clear()

    def _press(self, position, pointer):
        if self.state in ("start", "game_over", "win", "pause"):
            if self.button.collidepoint(position):
                if self.state == "pause":
                    self.toggle_pause()
                else:
                    self.restart()
            return
        pause = getattr(self.c, "PAUSE_RECT", pygame.Rect(890, 20, 48, 44))
        duck = getattr(self.c, "CROUCH_RECT", pygame.Rect(22, 460, 138, 58))
        if pause.collidepoint(position):
            self.toggle_pause()
        elif duck.collidepoint(position):
            self.touches.add(pointer)
        else:
            self.game["player"].jump()

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if sys.platform == "emscripten":
                    self.toggle_pause()
                else:
                    self.running = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.state in ("start", "game_over", "win"):
                    self.restart()
                elif self.state == "pause":
                    self.toggle_pause()
            elif event.key == pygame.K_p:
                self.toggle_pause()
            elif (
                event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w)
                and self.state == "play"
            ):
                self.game["player"].jump()
        elif event.type == pygame.WINDOWFOCUSLOST:
            if self.state == "play":
                self.state = "pause"
            self.touches.clear()
        elif event.type == pygame.FINGERDOWN:
            self._press(
                (event.x * self.c.WIDTH, event.y * self.c.HEIGHT), event.finger_id
            )
        elif event.type == pygame.FINGERUP:
            self.touches.discard(event.finger_id)
        elif (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and not getattr(event, "touch", False)
        ):
            self._press(event.pos, "mouse")
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.touches.discard("mouse")

    def update(self):
        if self.state != "play":
            return
        crouch = getattr(self.game["player"], "crouch", None)
        if callable(crouch):
            keys = pygame.key.get_pressed()
            crouch(bool(self.touches or keys[pygame.K_DOWN] or keys[pygame.K_s]))
        hit = update_game(self.game, self.background, self.c)
        if hit:
            self.state = "game_over"
            self.game["player"].dead = True
        elif self.game["score"] >= TARGET_GIFTS:
            self.state = "win"
        if self.game["score"] > self.best:
            self.best = self.game["score"]
            save_record(self.best)

    def draw(self, screen, font):
        self.background.draw(screen)
        for name in ("gifts", "obstacles"):
            for obj in self.game[name]:
                obj.draw(screen)
        self.game["player"].draw(screen)
        hud = getattr(self.c, "draw_hud", None)
        if hud and self.state != "start":
            hud(screen, font, self.game, self.best)
        else:
            self.c.draw_score(screen, font, self.game["score"])
        if self.state == "start":
            self.c.draw_start_screen(screen, font, self.button)
        elif self.state == "game_over":
            self.c.draw_game_over(screen, font, self.game["score"], self.button)
        elif self.state == "pause":
            draw = getattr(self.c, "draw_pause", None)
            if draw:
                draw(screen, font, self.button)
        elif self.state == "win":
            draw = getattr(self.c, "draw_win", None)
            if draw:
                draw(screen, font, self.game["score"], self.button)


async def async_main():
    components = load_components()
    try:
        pygame.init()
        screen = pygame.display.set_mode((components.WIDTH, components.HEIGHT))
        pygame.display.set_caption(TITLE)
        font = pygame.font.Font(None, 36)
        clock = pygame.time.Clock()
        app = Game(components)
        while app.running:
            for event in pygame.event.get():
                app.handle_event(event)
                if not app.running:
                    break
            if not app.running:
                break
            app.update()
            app.draw(screen, font)
            pygame.display.flip()
            clock.tick(components.FPS)
            await asyncio.sleep(0)
        return 0
    finally:
        pygame.quit()


def main():
    return asyncio.run(async_main())


if __name__ == "__main__":
    asyncio.run(async_main())
