import pygame
from assets import SPRITES, interface_image, load_image, player_frame
from settings import ACCENT, HEIGHT, INK, MUTED, PANEL, TARGET_GIFTS, WIDTH

PAUSE_RECT = pygame.Rect(WIDTH - 70, 20, 48, 44)
JUMP_RECT = pygame.Rect(WIDTH - 160, HEIGHT - 80, 138, 58)
CROUCH_RECT = pygame.Rect(22, HEIGHT - 80, 138, 58)


def text(screen, value, size, center, color=INK):
    font = pygame.font.Font(None, size)
    rendered = font.render(str(value), True, color)
    screen.blit(rendered, rendered.get_rect(center=center))


def panel(screen, rect, alpha=230):
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(layer, (*PANEL, alpha), layer.get_rect(), border_radius=22)
    pygame.draw.rect(layer, (107, 91, 152, 180), layer.get_rect(), 1, border_radius=22)
    screen.blit(layer, rect)


def draw_button(screen, font, label, rect):
    pygame.draw.rect(screen, (21, 86, 100), rect.move(0, 4), border_radius=12)
    pygame.draw.rect(screen, ACCENT, rect, border_radius=12)
    text(screen, label, 30, rect.center, (24, 40, 66))


def _veil(screen):
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((18, 16, 45, 140))
    screen.blit(overlay, (0, 0))


def draw_score(screen, font, score):
    panel(screen, pygame.Rect(20, 20, 165, 48))
    gift = load_image(str(SPRITES / "collectable" / "padark1.png"), (30, 27), trim=True)
    screen.blit(gift, (34, 30))
    text(screen, f"{score} / {TARGET_GIFTS}", 28, (116, 45))


def draw_hud(screen, font, game, best):
    draw_score(screen, font, game["score"])
    text(screen, "SAVE SANTA", 27, (WIDTH // 2, 34))
    text(
        screen,
        f"BEST {best}    |    {int(game['distance'])} m",
        22,
        (WIDTH // 2, 58),
        MUTED,
    )
    panel(screen, PAUSE_RECT)
    image = interface_image(0, (28, 28))
    screen.blit(image, image.get_rect(center=PAUSE_RECT.center))
    progress = min(1, game["score"] / TARGET_GIFTS)
    pygame.draw.rect(screen, (67, 58, 103), (20, 76, 165, 4), border_radius=2)
    if progress:
        pygame.draw.rect(
            screen, ACCENT, (20, 76, round(165 * progress), 4), border_radius=2
        )
    for rect, label in ((CROUCH_RECT, "DUCK"), (JUMP_RECT, "JUMP")):
        panel(screen, rect, 180)
        text(screen, label, 22, rect.center)
    text(screen, "DOWN / S", 17, (CROUCH_RECT.centerx, HEIGHT - 12), MUTED)
    text(screen, "SPACE / UP", 17, (JUMP_RECT.centerx, HEIGHT - 12), MUTED)
    notice = game.get("notice", 0)
    if notice > 0:
        text(
            screen,
            "+1 GIFT",
            28,
            (game["player"].rect.centerx + 50, 290 - (40 - notice)),
            ACCENT,
        )


def draw_start_screen(screen, font, button_rect):
    _veil(screen)
    panel(screen, pygame.Rect(235, 72, 490, 370))
    text(screen, "A LITTLE SNOWMAN. A BIG MISSION.", 22, (480, 112), ACCENT)
    text(screen, "SAVE SANTA", 76, (480, 172))
    text(screen, "Recover 12 lost gifts and save Christmas.", 25, (480, 222), MUTED)
    text(screen, "Jump over ice. Duck under flying robots.", 23, (480, 255), MUTED)
    hero = player_frame(4, (80, 80))
    screen.blit(hero, hero.get_rect(center=(480, 300)))
    button_rect.size = (230, 86)
    button_rect.center = (480, 373)
    start = interface_image(2, button_rect.size)
    screen.blit(start, button_rect)
    text(screen, "ENTER TO START     /     P TO PAUSE", 19, (480, 511), MUTED)


def draw_game_over(screen, font, score, button_rect):
    button_rect.size = (240, 60)
    _veil(screen)
    panel(screen, pygame.Rect(245, 98, 470, 340))
    text(screen, "ONE MORE TRY?", 55, (480, 157))
    text(screen, "Santa is still counting on you.", 25, (480, 209), MUTED)
    text(screen, f"{score} / {TARGET_GIFTS} GIFTS RECOVERED", 29, (480, 261), ACCENT)
    hero = player_frame(1, (72, 72))
    screen.blit(hero, hero.get_rect(center=(480, 310)))
    button_rect.center = (480, 382)
    draw_button(screen, font, "TRY AGAIN", button_rect)
    text(screen, "ENTER TO RESTART", 19, (480, 474), MUTED)


def draw_pause(screen, font, button_rect):
    button_rect.size = (240, 60)
    _veil(screen)
    panel(screen, pygame.Rect(275, 139, 410, 260))
    image = interface_image(1, (204, 96))
    screen.blit(image, image.get_rect(center=(480, 205)))
    text(screen, "Take a breath. The snow can wait.", 23, (480, 285), MUTED)
    button_rect.center = (480, 347)
    draw_button(screen, font, "CONTINUE", button_rect)


def draw_win(screen, font, score, button_rect):
    button_rect.size = (240, 60)
    _veil(screen)
    panel(screen, pygame.Rect(230, 86, 500, 355))
    text(screen, "CHRISTMAS SAVED!", 53, (480, 150), ACCENT)
    text(screen, "All 12 gifts are back. Santa can take off!", 25, (480, 207))
    for index in range(3):
        gift = load_image(
            str(SPRITES / "collectable" / f"padark{index + 1}.png"), (55, 47), trim=True
        )
        screen.blit(gift, gift.get_rect(center=(400 + index * 80, 276)))
    text(screen, "Thanks for being Santa's little hero.", 24, (480, 327), MUTED)
    button_rect.center = (480, 388)
    draw_button(screen, font, "PLAY AGAIN", button_rect)
