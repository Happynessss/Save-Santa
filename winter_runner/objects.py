import math
import random
from typing import ClassVar

import pygame
from assets import SPRITES, background_layer, load_image
from settings import BG_SPEED, GAME_SPEED, GROUND_Y, HEIGHT, SKY, WIDTH


class Obstacle:
    SIZES: ClassVar[dict] = {"ice": (54, 44), "robot": (64, 62)}
    KINDS = tuple(SIZES)

    def __init__(self, kind=None, x=None, speed=None):
        self.kind = random.choice(self.KINDS) if kind is None else kind
        self.speed = GAME_SPEED if speed is None else speed
        self.rect = pygame.Rect(0, 0, *self.SIZES[self.kind])
        self.rect.x = WIDTH + 24 if x is None else x
        self.rect.bottom = GROUND_Y - (44 if self.kind == "robot" else 0)
        self._x = float(self.rect.x)
        files = sorted((SPRITES / "obstacles").glob("*.png"))
        path = files[0 if self.kind == "ice" else 1]
        self._sprite = load_image(str(path), self.rect.size, trim=True)

    def update(self, speed=None):
        if speed is not None:
            self.speed = speed
        self._x -= self.speed
        self.rect.x = round(self._x)

    def draw(self, screen):
        screen.blit(self._sprite, self.rect)

    def is_off_screen(self):
        return self.rect.right <= 0


class Gift:
    SIZE = (34, 30)
    VARIANTS = 3

    def __init__(self, height=None, kind=None, x=None, speed=None):
        self.kind = random.randrange(3) if kind is None else kind % 3
        self.speed = GAME_SPEED if speed is None else speed
        self.rect = pygame.Rect(0, 0, *self.SIZE)
        self.rect.x = WIDTH + 24 if x is None else x
        self.rect.y = (
            random.choice((GROUND_Y - 46, GROUND_Y - 114, GROUND_Y - 168))
            if height is None
            else height
        )
        self._x = float(self.rect.x)
        self._sprite = load_image(
            str(SPRITES / "collectable" / f"padark{self.kind + 1}.png"),
            self.rect.size,
            trim=True,
        )

    def update(self, speed=None):
        if speed is not None:
            self.speed = speed
        self._x -= self.speed
        self.rect.x = round(self._x)

    def draw(self, screen):
        screen.blit(self._sprite, self.rect)

    def is_off_screen(self):
        return self.rect.right <= 0


class Background:
    def __init__(self):
        self.x = 0.0
        self.far_x = 0.0
        self.world_speed = GAME_SPEED
        self.mountains = load_image(str(background_layer(1)), (WIDTH, HEIGHT))
        self.ground = load_image(str(background_layer(0)), (WIDTH, HEIGHT))
        self.snow = [(i * 137 % WIDTH, i * 83 % HEIGHT, 1 + i % 3) for i in range(30)]
        self.frame = 0

    def update(self):
        self.x = (self.x + self.world_speed) % WIDTH
        self.far_x = (self.far_x + self.world_speed * BG_SPEED / GAME_SPEED) % WIDTH
        self.frame += 1

    def draw(self, screen):
        screen.fill(SKY)
        pygame.draw.circle(screen, (238, 224, 240), (804, 132), 34)
        pygame.draw.circle(screen, SKY, (790, 120), 33)
        for index in range(28):
            x, y = (index * 137 + 30) % WIDTH, (index * 71 + 25) % 240
            pygame.draw.circle(screen, (163, 154, 201), (x, y), 1)
        far = int(self.far_x)
        # The supplied layers tile at the same snow line as the collision plane.
        for offset in (far, far - WIDTH):
            screen.blit(self.mountains, (-offset, 0))
        for offset in (int(self.x), int(self.x) - WIDTH):
            screen.blit(self.ground, (-offset, 0))
        for x, y, radius in self.snow:
            px = int(x - self.frame * 0.35 + math.sin(self.frame / 80 + x) * 5) % WIDTH
            py = int(y + self.frame * (0.3 + radius * 0.15)) % HEIGHT
            pygame.draw.circle(screen, (239, 234, 255), (px, py), radius)
