"""Winter Runner UI drawing and resilient image loading helpers."""

from pathlib import Path
import warnings

import pygame

try:
    import settings
except ImportError:  # Keep this module usable in isolated UI tests.
    settings = None


_PROJECT_DIR = Path(__file__).resolve().parent
_WARNED_IMAGES = set()


def _setting(name, default):
    return getattr(settings, name, default) if settings is not None else default


def _resolve_image_path(path):
    path = Path(path)
    if path.is_absolute():
        return path
    # Resolve relative to this module, not the process's current directory.
    return _PROJECT_DIR / path


def _placeholder(size, path):
    """Make a safe, transparent placeholder when an image is unavailable."""
    width, height = size
    width, height = max(1, int(width)), max(1, int(height))
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    key = str(path).lower()
    if "background" in key:
        surface.fill((187, 220, 241))
        pygame.draw.circle(surface, (242, 249, 255), (width // 5, height // 4), max(3, height // 12))
        pygame.draw.polygon(surface, (220, 238, 250), [(0, height), (width // 2, height // 3), (width, height)])
    elif "gift" in key or "collect" in key:
        pygame.draw.rect(surface, (205, 55, 75), surface.get_rect().inflate(-2, -2), border_radius=max(2, width // 10))
        pygame.draw.rect(surface, (255, 218, 100), (width // 2 - max(1, width // 14), 1, max(2, width // 7), height - 2))
        pygame.draw.rect(surface, (255, 218, 100), (1, height // 2 - max(1, height // 14), width - 2, max(2, height // 7)))
    elif "character" in key or "player" in key:
        pygame.draw.circle(surface, (75, 151, 196), (width // 2, height // 3), max(3, min(width, height) // 5))
        pygame.draw.rect(surface, (75, 151, 196), (width // 4, height // 2, width // 2, max(2, height // 2 - 1)), border_radius=max(2, width // 8))
    else:
        pygame.draw.rect(surface, (110, 157, 184), surface.get_rect().inflate(-2, -2), border_radius=max(2, min(width, height) // 10))
        pygame.draw.line(surface, (255, 255, 255), (2, height - 3), (width - 3, 2), max(1, min(width, height) // 12))
    return surface


def load_image(path, size):
    """Load and scale an image, returning a placeholder instead of failing.

    Relative paths are anchored at the project directory. Missing, damaged,
    unsupported, or unconvertible images are reported once and replaced with a
    transparent Pygame placeholder of the requested size.
    """
    if size is None or len(size) != 2:
        raise ValueError("size must be a (width, height) pair")
    target_size = (max(1, int(size[0])), max(1, int(size[1])))
    resolved = _resolve_image_path(path)
    try:
        image = pygame.image.load(str(resolved))
        if pygame.display.get_init() and pygame.display.get_surface() is not None:
            image = image.convert_alpha()
        else:
            image = image.copy()
        if image.get_size() != target_size:
            image = pygame.transform.smoothscale(image, target_size)
        return image
    except (OSError, pygame.error, ValueError) as exc:
        warning_key = str(resolved)
        if warning_key not in _WARNED_IMAGES:
            warnings.warn(f"Could not load image '{resolved}': {exc}. Using a placeholder.", RuntimeWarning, stacklevel=2)
            _WARNED_IMAGES.add(warning_key)
        return _placeholder(target_size, resolved)


def _as_rect(rect):
    return rect.copy() if isinstance(rect, pygame.Rect) else pygame.Rect(rect)


def _draw_centered_text(screen, font, text, center, color):
    rendered = font.render(str(text), True, color)
    screen.blit(rendered, rendered.get_rect(center=center))


def _draw_winter_backdrop(screen):
    width, height = screen.get_size()
    sky = _setting("BLUE", (172, 214, 239))
    screen.fill(sky)
    # Snowy hills and a ground strip make both menus feel part of the game.
    pygame.draw.polygon(screen, (214, 236, 249), [(0, int(height * .68)), (int(width * .2), int(height * .40)), (int(width * .42), int(height * .68))])
    pygame.draw.polygon(screen, (231, 244, 252), [(int(width * .25), int(height * .68)), (int(width * .57), int(height * .32)), (int(width * .88), int(height * .68))])
    ground_y = int(height * .78)
    pygame.draw.rect(screen, (245, 250, 253), (0, ground_y, width, height - ground_y))
    pygame.draw.line(screen, (174, 207, 224), (0, ground_y), (width, ground_y), 2)
    # Deterministic snow dots keep screens visually lively without random flicker.
    for index in range(18):
        x = (index * 97 + 31) % max(1, width)
        y = (index * 53 + 24) % max(1, ground_y)
        pygame.draw.circle(screen, (245, 251, 255), (x, y), 2 if index % 3 else 3)


def draw_button(screen, font, text, rect):
    """Draw a high contrast rounded button with centered text."""
    button = _as_rect(rect)
    pygame.draw.rect(screen, (31, 91, 126), button.move(0, 4), border_radius=12)
    pygame.draw.rect(screen, (69, 151, 190), button, border_radius=12)
    pygame.draw.rect(screen, (180, 226, 244), button, width=2, border_radius=12)
    _draw_centered_text(screen, font, text, button.center, (255, 255, 255))


def draw_score(screen, font, score):
    """Draw the gift counter in the upper-right corner."""
    width, _ = screen.get_size()
    label = font.render(str(max(0, int(score))), True, (31, 65, 82))
    box = pygame.Rect(0, 0, label.get_width() + 60, max(40, label.get_height() + 18))
    box.topright = (width - 18, 16)
    pygame.draw.rect(screen, (246, 251, 254), box, border_radius=12)
    pygame.draw.rect(screen, (117, 174, 199), box, width=2, border_radius=12)
    icon_center = (box.left + 21, box.centery)
    pygame.draw.rect(screen, (205, 55, 75), (icon_center[0] - 9, icon_center[1] - 9, 18, 18), border_radius=3)
    pygame.draw.rect(screen, (255, 220, 104), (icon_center[0] - 2, icon_center[1] - 9, 4, 18))
    pygame.draw.rect(screen, (255, 220, 104), (icon_center[0] - 9, icon_center[1] - 2, 18, 4))
    screen.blit(label, label.get_rect(midleft=(box.left + 39, box.centery)))


def draw_start_screen(screen, font, button_rect):
    """Draw the Winter Runner title screen and Start button."""
    _draw_winter_backdrop(screen)
    width, height = screen.get_size()
    title_font = pygame.font.Font(None, max(48, min(88, width // 10)))
    subtitle_font = pygame.font.Font(None, max(24, min(36, width // 22)))
    _draw_centered_text(screen, title_font, "Winter Runner", (width // 2, int(height * .28)), (31, 76, 105))
    _draw_centered_text(screen, subtitle_font, "Jump over obstacles and collect gifts!", (width // 2, int(height * .42)), (49, 91, 114))
    draw_button(screen, font, "Start", button_rect)


def draw_game_over(screen, font, score, button_rect):
    """Draw the game over screen, final gift count, and Restart button."""
    _draw_winter_backdrop(screen)
    width, height = screen.get_size()
    title_font = pygame.font.Font(None, max(52, min(92, width // 9)))
    info_font = pygame.font.Font(None, max(27, min(40, width // 20)))
    _draw_centered_text(screen, title_font, "Game Over", (width // 2, int(height * .27)), (137, 54, 66))
    _draw_centered_text(screen, info_font, f"Gifts collected: {max(0, int(score))}", (width // 2, int(height * .43)), (49, 91, 114))
    draw_button(screen, font, "Restart", button_rect)
