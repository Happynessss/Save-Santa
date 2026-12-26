"""Collision and collectible helpers for Winter Runner."""


def _player_hitbox(player):
    """Return a forgiving hitbox inset slightly from the player's visual rect."""
    rect = player.rect
    # Shrink the full width/height by about 12%, preserving tiny rectangles.
    width_inset = min((rect.width - 1) // 2, max(1, round(rect.width * 0.06))) if rect.width > 1 else 0
    height_inset = min((rect.height - 1) // 2, max(1, round(rect.height * 0.06))) if rect.height > 1 else 0
    return rect.inflate(-2 * width_inset, -2 * height_inset)


def check_collision(player, obstacles):
    """Return True when the player's inset hitbox intersects an obstacle."""
    player_rect = _player_hitbox(player)
    return any(player_rect.colliderect(obstacle.rect) for obstacle in obstacles)


def collect_gifts(player, gifts):
    """Remove gifts touched by the player and return the number collected.

    Iterating over a snapshot avoids skipping items while the original list is
    being modified. Each gift is removed once, so it cannot be counted again.
    """
    player_rect = player.rect
    collected = 0
    for gift in gifts[:]:
        if player_rect.colliderect(gift.rect):
            gifts.remove(gift)
            collected += 1
    return collected
