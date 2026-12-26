def _player_hitbox(player):
    rect = player.rect
    dx = min(max(0, (rect.width - 1) // 2), max(1, round(rect.width * 0.06)))
    dy = min(max(0, (rect.height - 1) // 2), max(1, round(rect.height * 0.06)))
    return rect.inflate(-2 * dx, -2 * dy)


def check_collision(player, obstacles):
    rect = _player_hitbox(player)
    return any(rect.colliderect(obstacle.rect) for obstacle in obstacles)


def collect_gifts(player, gifts):
    collected = [gift for gift in gifts if player.rect.colliderect(gift.rect)]
    gifts[:] = [gift for gift in gifts if gift not in collected]
    return len(collected)
