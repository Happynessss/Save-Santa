from functools import lru_cache
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent
SPRITES = ROOT / "sprites"


@lru_cache(maxsize=96)
def load_image(path, size, trim=False, flip=False):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    image = pygame.image.load(str(path))
    if pygame.display.get_surface() is not None:
        image = image.convert_alpha()
    if trim:
        bounds = image.get_bounding_rect()
        if bounds.width and bounds.height:
            image = image.subsurface(bounds).copy()
    if flip:
        image = pygame.transform.flip(image, True, False)
    return pygame.transform.smoothscale(image, size)


def player_frame(index, size=(96, 96)):
    path = sorted((SPRITES / "player").glob("*.png"))[index - 1]
    return load_image(str(path), size, flip=True)


def background_layer(index):
    return sorted((SPRITES / "backround").glob("*.png"))[index]


def interface_image(index, size):
    path = sorted((SPRITES / "game").glob("*.png"))[index]
    return load_image(str(path), size, trim=True)
