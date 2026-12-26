"""Winter Runner's frame-based game loop and integration entry point.

Run ``python winter_runner/main.py`` from the repository root. Component
signatures follow README.md; their implementation belongs to other teammates.
"""

import importlib
import random
import sys
from types import SimpleNamespace

import pygame

# Timers count simulation frames, matching the no-argument update() contract.
OBSTACLE_INTERVAL = (90, 150)
GIFT_INTERVAL = (45, 100)


def load_components():
    """Check every teammate's exports before opening a window."""
    required = {
        "settings": ("WIDTH", "HEIGHT", "FPS"),
        "player": ("Player",),
        "objects": ("Obstacle", "Gift", "Background"),
        "collisions": ("check_collision", "collect_gifts"),
        "ui": ("draw_score", "draw_start_screen", "draw_game_over"),
    }
    exports = {}
    missing = []
    for module_name, names in required.items():
        module = importlib.import_module(module_name)
        for name in names:
            if not hasattr(module, name):
                missing.append(f"{module_name}.{name}")
            else:
                exports[name] = getattr(module, name)
    if missing:
        raise RuntimeError("Components are not implemented: " + ", ".join(missing))
    for name in ("WIDTH", "HEIGHT", "FPS"):
        value = exports[name]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise RuntimeError(f"settings.{name} must be a positive integer")
    for name, value in exports.items():
        if name not in ("WIDTH", "HEIGHT", "FPS") and not callable(value):
            raise RuntimeError(f"{name} must be callable")
    return SimpleNamespace(**exports)


def reset_game(player_factory=None):
    """Create independent state for a new run; factories also enable tests."""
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
    }


def update_spawns(game, obstacle_factory=None, gift_factory=None, rng=None):
    """Tick timers once and skip candidates overlapping existing objects.

    Check both spawn directions, including when both timers expire together.
    Rejected candidates reset their timer to avoid retrying every frame.
    """
    if obstacle_factory is None or gift_factory is None:
        from objects import Gift, Obstacle

        obstacle_factory = obstacle_factory or Obstacle
        gift_factory = gift_factory or Gift
    if rng is None:
        rng = random
    for timer, own, other, factory, interval in (
        ("obstacle_timer", "obstacles", "gifts", obstacle_factory, OBSTACLE_INTERVAL),
        ("gift_timer", "gifts", "obstacles", gift_factory, GIFT_INTERVAL),
    ):
        game[timer] -= 1
        if game[timer] <= 0:
            candidate = factory()
            if not any(
                candidate.rect.colliderect(obj.rect) for obj in game[own] + game[other]
            ):
                game[own].append(candidate)
            game[timer] = rng.randint(*interval)


def update_game(game, background, components):
    """Advance one play frame, returning whether the player hit an obstacle."""
    background.update()
    game["player"].update()
    for name in ("obstacles", "gifts"):
        for obj in game[name]:
            obj.update()
        # Keep the original list: collision code may hold a reference to it.
        game[name][:] = [obj for obj in game[name] if obj.rect.right > 0]
    update_spawns(game, components.Obstacle, components.Gift)
    game["score"] += components.collect_gifts(game["player"], game["gifts"])
    return components.check_collision(game["player"], game["obstacles"])


def draw_game(screen, font, game, background, components):
    """Render the world in a consistent back-to-front order."""
    background.draw(screen)
    for name in ("gifts", "obstacles"):
        for obj in game[name]:
            obj.draw(screen)
    game["player"].draw(screen)
    components.draw_score(screen, font, game["score"])


def main():
    """Run the start/play/game-over state machine; always release SDL."""
    components = load_components()
    try:
        pygame.init()
        screen = pygame.display.set_mode((components.WIDTH, components.HEIGHT))
        pygame.display.set_caption("Winter Runner")
        clock = pygame.time.Clock()
        font = pygame.font.Font(None, 36)
        button_rect = pygame.Rect(0, 0, 240, 60)
        button_rect.center = (components.WIDTH // 2, components.HEIGHT * 2 // 3)
        background = components.Background()
        game = reset_game(components.Player)
        state = "start"
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    running = False
                    break
                activate = (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and button_rect.collidepoint(event.pos)
                ) or (
                    event.type == pygame.KEYDOWN
                    and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                )
                if state in ("start", "game_over") and activate:
                    game = reset_game(components.Player)
                    background = components.Background()
                    state = "play"
                elif (
                    state == "play"
                    and event.type == pygame.KEYDOWN
                    and event.key == pygame.K_SPACE
                ):
                    game["player"].jump()

            if not running:
                break
            if state == "play":
                # Crouch is optional in the agreed Player interface.
                crouch = getattr(game["player"], "crouch", None)
                if callable(crouch):
                    keys = pygame.key.get_pressed()
                    crouch(bool(keys[pygame.K_DOWN] or keys[pygame.K_s]))
                if update_game(game, background, components):
                    state = "game_over"

            draw_game(screen, font, game, background, components)
            if state == "start":
                components.draw_start_screen(screen, font, button_rect)
            elif state == "game_over":
                components.draw_game_over(screen, font, game["score"], button_rect)
            pygame.display.flip()
            clock.tick(components.FPS)
        return 0
    finally:
        pygame.quit()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ImportError, RuntimeError) as exc:
        print(f"Winter Runner could not start: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
