"""Moving obstacles, gifts, and a seamless procedural winter background."""

from pathlib import Path
import math
import random

import pygame

try:
    import settings
except ImportError:  # Allows isolated tests with safe defaults.
    settings = None

try:
    from ui import load_image
except ImportError:  # UI may be added by another team member later.
    load_image = None


def _setting(name, default):
    return getattr(settings, name, default) if settings is not None else default


def _asset_path(*parts):
    return Path(__file__).resolve().parent.joinpath("assets", *parts)


def _scaled_asset(path, size):
    if load_image is not None and path.is_file():
        return load_image(path, size)
    return None


def _draw_snowman(surface):
    width, height = surface.get_size()
    center_x = width // 2
    bottom = height - 3
    bottom_radius = max(8, min(width, height) // 3)
    head_radius = max(6, bottom_radius * 2 // 3)
    pygame.draw.circle(surface, (250, 253, 255), (center_x, bottom - bottom_radius), bottom_radius)
    pygame.draw.circle(surface, (250, 253, 255), (center_x, bottom - 2 * bottom_radius - head_radius + 2), head_radius)
    pygame.draw.circle(surface, (67, 91, 105), (center_x - max(2, head_radius // 3), bottom - 2 * bottom_radius - head_radius), 2)
    pygame.draw.circle(surface, (67, 91, 105), (center_x + max(2, head_radius // 3), bottom - 2 * bottom_radius - head_radius), 2)
    pygame.draw.polygon(surface, (237, 143, 55), [(center_x, bottom - 2 * bottom_radius - head_radius + 3), (center_x + head_radius, bottom - 2 * bottom_radius - head_radius + 6), (center_x, bottom - 2 * bottom_radius - head_radius + 8)])
    pygame.draw.rect(surface, (182, 48, 63), (center_x - bottom_radius, bottom - 2 * bottom_radius, bottom_radius * 2, 5))
    pygame.draw.line(surface, (115, 83, 59), (center_x - bottom_radius, bottom - bottom_radius), (center_x - bottom_radius - 7, bottom - bottom_radius - 8), 2)
    pygame.draw.line(surface, (115, 83, 59), (center_x + bottom_radius, bottom - bottom_radius), (center_x + bottom_radius + 7, bottom - bottom_radius - 8), 2)


def _draw_obstacle_placeholder(surface, kind):
    width, height = surface.get_size()
    if kind == "snowman":
        _draw_snowman(surface)
    elif kind == "snowdrift":
        pygame.draw.ellipse(surface, (239, 248, 253), (1, height // 3, width - 2, height * 2 // 3 - 1))
        pygame.draw.arc(surface, (194, 224, 241), (width // 5, height // 3, width * 3 // 5, height // 2), 0, 3.14, 2)
    elif kind == "tree":
        base_y = height - 3
        pygame.draw.polygon(surface, (43, 113, 89), [(width // 2, 2), (width - 2, height // 2), (2, height // 2)])
        pygame.draw.polygon(surface, (57, 137, 105), [(width // 2, height // 4), (width - 1, height * 3 // 4), (1, height * 3 // 4)])
        pygame.draw.polygon(surface, (43, 113, 89), [(width // 2, height // 2), (width - 1, base_y - 4), (1, base_y - 4)])
        pygame.draw.rect(surface, (119, 82, 56), (width * 2 // 5, base_y - 4, width // 5, 7))
        pygame.draw.circle(surface, (255, 213, 93), (width // 2, max(5, height // 9)), max(3, width // 12))
    else:  # ice block
        points = [(width // 5, 2), (width * 4 // 5, 2), (width - 2, height // 4), (width - 2, height * 4 // 5), (width * 3 // 4, height - 2), (2, height - 2), (2, height // 3)]
        pygame.draw.polygon(surface, (139, 208, 232), points)
        pygame.draw.polygon(surface, (217, 245, 255), [(width // 5, 5), (width // 2, height // 5), (width // 3, height // 2)])
        pygame.draw.polygon(surface, (90, 174, 207), points, 2)


class Obstacle:
    """A world obstacle that moves left and exposes a Pygame rect hitbox."""

    SIZES = {
        "snowman": (48, 74),
        "snowdrift": (70, 38),
        "tree": (52, 78),
        "ice": (48, 48),
    }
    KINDS = tuple(SIZES)
    ASSET_NAMES = {
        "snowman": "obstacle_snowman.png",
        "snowdrift": "obstacle_snowdrift.png",
        "tree": "obstacle_tree.png",
        "ice": "obstacle_ice.png",
    }

    def __init__(self, kind=None, x=None, speed=None, ground_y=None, size=None):
        self.kind = kind if kind in self.SIZES else random.choice(self.KINDS)
        self.speed = float(_setting("GAME_SPEED", 7.0) if speed is None else speed)
        self.ground_y = int(_setting("GROUND_Y", 440) if ground_y is None else ground_y)
        width, height = size or self.SIZES[self.kind]
        self.rect = pygame.Rect(0, self.ground_y - int(height), int(width), int(height))
        if x is None:
            x = int(_setting("WIDTH", 960)) + 12
        self.rect.x = int(x)
        self._x = float(self.rect.x)
        self._sprite = None
        self._placeholder = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        _draw_obstacle_placeholder(self._placeholder, self.kind)
        asset = _asset_path("Obstacles", self.ASSET_NAMES[self.kind])
        self._sprite = _scaled_asset(asset, self.rect.size) or self._placeholder

    def update(self, speed=None):
        """Move left; an optional speed lets the game tune difficulty live."""
        if speed is not None:
            self.speed = float(speed)
        self._x -= self.speed
        self.rect.x = round(self._x)

    def draw(self, screen):
        screen.blit(self._sprite, self.rect)

    def is_off_screen(self):
        return self.rect.right <= 0


def _draw_gift_placeholder(surface, variant):
    width, height = surface.get_size()
    palette = ((202, 54, 73), (54, 137, 191), (75, 154, 100), (145, 86, 170))
    color = palette[variant % len(palette)]
    rect = surface.get_rect().inflate(-2, -2)
    pygame.draw.rect(surface, color, rect, border_radius=max(2, width // 8))
    ribbon = (255, 220, 105)
    pygame.draw.rect(surface, ribbon, (width // 2 - max(1, width // 12), 1, max(2, width // 6), height - 2))
    pygame.draw.rect(surface, ribbon, (1, height // 2 - max(1, height // 12), width - 2, max(2, height // 6)))
    pygame.draw.ellipse(surface, ribbon, (width // 2 - width // 5, 1, width // 4, max(4, height // 4)), 2)
    pygame.draw.ellipse(surface, ribbon, (width // 2, 1, width // 4, max(4, height // 4)), 2)


class Gift:
    """A collectible gift; collection and scoring belong to collisions.py."""

    SIZE = (30, 30)
    VARIANTS = 4

    def __init__(self, height=None, kind=None, x=None, speed=None, ground_y=None, size=None):
        self.kind = random.randrange(self.VARIANTS) if kind is None else int(kind) % self.VARIANTS
        self.speed = float(_setting("GAME_SPEED", 7.0) if speed is None else speed)
        self.ground_y = int(_setting("GROUND_Y", 440) if ground_y is None else ground_y)
        self.rect = pygame.Rect(0, 0, *(size or self.SIZE))
        heights = (self.ground_y - 64, self.ground_y - 105, self.ground_y - 145)
        self.rect.y = int(random.choice(heights) if height is None else height)
        self.rect.x = int(_setting("WIDTH", 960) + 18 if x is None else x)
        self._x = float(self.rect.x)
        filename = f"gift_{self.kind + 1:02d}.png"
        asset = _asset_path("Collectibles", filename)
        self._placeholder = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        _draw_gift_placeholder(self._placeholder, self.kind)
        self._sprite = _scaled_asset(asset, self.rect.size) or self._placeholder

    def update(self, speed=None):
        if speed is not None:
            self.speed = float(speed)
        self._x -= self.speed
        self.rect.x = round(self._x)

    def draw(self, screen):
        screen.blit(self._sprite, self.rect)

    def is_off_screen(self):
        return self.rect.right <= 0


def _draw_hills(surface):
    width, height = surface.get_size()
    points = []
    step = max(1, width // 64)
    for x in range(0, width + 1, step):
        phase = 2 * math.pi * x / width
        y = int(height * (0.61 - 0.14 * math.sin(phase) - 0.07 * math.sin(2 * phase + 0.8)))
        points.append((x, y))
    if points[-1][0] != width:
        phase = 2 * math.pi
        points.append((width, int(height * (0.61 - 0.14 * math.sin(phase) - 0.07 * math.sin(2 * phase + 0.8)))))
    # Both ends use the same periodic height and slope, so the tile edge joins.
    pygame.draw.polygon(surface, (210, 232, 246), [(0, height), *points, (width, height)])


def _draw_forest(surface):
    width, height = surface.get_size()
    tree_width = max(20, width // 20)
    count = max(12, width // 80)
    count += (-count) % 3  # The tree variation repeats at the tile boundary.
    spacing = width / count
    for index in range(-1, count + 1):
        x = round((index + 0.5) * spacing - tree_width / 2)
        variant = index % 3
        base_y = height - variant * (height // 16)
        tree_h = height // 2 + variant * (height // 12)
        pygame.draw.polygon(surface, (115, 170, 173), [(x + tree_width // 2, base_y - tree_h), (x + tree_width, base_y), (x, base_y)])
        pygame.draw.polygon(surface, (80, 139, 133), [(x + tree_width // 2, base_y - tree_h // 2), (x + tree_width, base_y), (x, base_y)])
        pygame.draw.rect(surface, (112, 88, 69), (x + tree_width * 2 // 5, base_y - 3, max(3, tree_width // 5), 8))


def _draw_ground(surface):
    width, height = surface.get_size()
    surface.fill((246, 251, 254))
    pygame.draw.line(surface, (173, 210, 229), (0, 1), (width, 1), 2)
    count = max(12, width // 40)
    count += count % 2  # Even count repeats the alternating snow pattern.
    step = width / count
    for index in range(-1, count + 1):
        x = round((index + 0.5) * step - 6)
        y = height // 2 + (index % 2) * 9
        pygame.draw.ellipse(surface, (222, 239, 248), (x, y, 12, 4))


class Background:
    """Seamlessly tiled winter scene with optional multi-speed parallax."""

    def __init__(self, width=None, height=None, speed=None, parallax=True):
        self.width = int(_setting("WIDTH", 960) if width is None else width)
        self.height = int(_setting("HEIGHT", 540) if height is None else height)
        self.speed = float(_setting("BG_SPEED", 2.0) if speed is None else speed)
        self.world_speed = float(_setting("GAME_SPEED", 7.0))
        self.parallax = bool(parallax)
        self.x = 0.0  # Kept for compatibility with the original starter scaffold.
        self._offsets = {"distant": 0.0, "middle": 0.0, "ground": 0.0}

        self._sky = pygame.Surface((self.width, self.height))
        self._sky.fill(_setting("BLUE", (172, 214, 239)))
        self._layers = {
            "distant": self._make_layer("distant", "background_distant.png", _draw_hills),
            "middle": self._make_layer("middle", "background_middle.png", _draw_forest),
            "ground": self._make_layer("ground", "ground.png", _draw_ground),
        }
        self._ground_height = max(72, self.height // 5)
        # Rebuild ground at its actual strip height, avoiding a stretched scene.
        ground_path = _asset_path("Background", "ground.png")
        ground_image = _scaled_asset(ground_path, (self.width, self._ground_height))
        if ground_image is None:
            ground_image = pygame.Surface((self.width, self._ground_height), pygame.SRCALPHA)
            _draw_ground(ground_image)
        self._layers["ground"] = ground_image
        self._scaled_layers = {}

    def _make_layer(self, key, filename, draw_fallback):
        size = (self.width, self.height)
        surface = pygame.Surface(size, pygame.SRCALPHA)
        image = _scaled_asset(_asset_path("Background", filename), size)
        if image is not None:
            return image
        draw_fallback(surface)
        return surface

    def update(self, speed=None):
        """Advance layer offsets. Passing speed updates the world speed live."""
        if speed is not None:
            self.world_speed = max(0.0, float(speed))
        if not self.parallax:
            distant_speed = middle_speed = self.world_speed
        else:
            distant_speed = min(max(0.0, self.speed), self.world_speed * 0.3)
            middle_speed = self.world_speed * 0.58
        self._offsets["distant"] = (self._offsets["distant"] - distant_speed) % self.width
        self._offsets["middle"] = (self._offsets["middle"] - middle_speed) % self.width
        self._offsets["ground"] = (self._offsets["ground"] - self.world_speed) % self.width
        self.x = self._offsets["ground"]

    def _draw_tiled(self, screen, layer, offset, y, height):
        image = self._layers[layer]
        if image.get_height() != height:
            cache_key = (layer, height)
            if cache_key not in self._scaled_layers:
                self._scaled_layers[cache_key] = pygame.transform.smoothscale(image, (self.width, height))
            image = self._scaled_layers[cache_key]
        x = -int(offset) % self.width
        screen.blit(image, (x - self.width, y))
        screen.blit(image, (x, y))

    def draw(self, screen):
        screen_width, screen_height = screen.get_size()
        if (screen_width, screen_height) != (self.width, self.height):
            # Adapt to the actual display size while preserving the same loop API.
            self.__init__(screen_width, screen_height, self.speed, self.parallax)
        screen.blit(self._sky, (0, 0))
        ground_top = self.height - self._ground_height
        self._draw_tiled(screen, "distant", self._offsets["distant"], 0, ground_top)
        self._draw_tiled(screen, "middle", self._offsets["middle"], self.height // 3, ground_top - self.height // 3)
        self._draw_tiled(screen, "ground", self._offsets["ground"], ground_top, self._ground_height)


class ObjectSpawner:
    """Configurable, fair spawn cadence for obstacles and gifts.

    Call ``update(obstacles, gifts, dt_ms)`` once per gameplay frame after
    moving current objects. It removes off-screen objects and may append at
    most one new object of each type per call. ``reset`` starts a fresh run.
    """

    def __init__(self, rng=None, difficulty=1.0):
        self.rng = rng or random.Random()
        self.difficulty = max(1.0, float(difficulty))
        self.reset()

    def _next_interval(self, setting_name, default):
        lower, upper = _setting(setting_name, default)
        return self.rng.uniform(float(lower), float(upper)) / self.difficulty

    def set_difficulty(self, multiplier, obstacles=None, gifts=None):
        """Raise world speed and spawn cadence together (1.0 is normal)."""
        self.difficulty = max(1.0, float(multiplier))
        speed = float(_setting("GAME_SPEED", 7.0)) * self.difficulty
        for items in (obstacles or (), gifts or ()):
            for item in items:
                item.speed = speed
        self.reset()

    def reset(self):
        self.obstacle_timer = self._next_interval("OBSTACLE_SPAWN_INTERVAL_MS", (1250, 1800))
        self.gift_timer = self._next_interval("GIFT_SPAWN_INTERVAL_MS", (900, 1450))

    def update(self, obstacles, gifts, dt_ms=1000 / 60):
        dt_ms = max(0.0, float(dt_ms))
        obstacles[:] = [obj for obj in obstacles if not obj.is_off_screen()]
        gifts[:] = [obj for obj in gifts if not obj.is_off_screen()]
        self.obstacle_timer -= dt_ms
        self.gift_timer -= dt_ms
        screen_width = int(_setting("WIDTH", 960))
        spawn_x = screen_width + 18
        min_gap = float(_setting("MIN_OBSTACLE_GAP", 370))

        if self.obstacle_timer <= 0:
            rightmost = max((obj.rect.right for obj in obstacles), default=float("-inf"))
            safe_gap = float(_setting("MIN_GIFT_OBSTACLE_GAP", 130))
            gift_blocks_spawn = any(abs(spawn_x - gift.rect.centerx) < safe_gap for gift in gifts)
            if spawn_x - rightmost >= min_gap and not gift_blocks_spawn:
                world_speed = float(_setting("GAME_SPEED", 7.0)) * self.difficulty
                obstacles.append(Obstacle(x=spawn_x, speed=world_speed))
                self.obstacle_timer = self._next_interval("OBSTACLE_SPAWN_INTERVAL_MS", (1250, 1800))

        if self.gift_timer <= 0:
            candidate_x = spawn_x + self.rng.randint(0, 90)
            safe_gap = float(_setting("MIN_GIFT_OBSTACLE_GAP", 130))
            blocked = any(abs(candidate_x - obstacle.rect.centerx) < safe_gap for obstacle in obstacles)
            if not blocked:
                world_speed = float(_setting("GAME_SPEED", 7.0)) * self.difficulty
                gifts.append(Gift(x=candidate_x, speed=world_speed))
            self.gift_timer = self._next_interval("GIFT_SPAWN_INTERVAL_MS", (900, 1450))
