import pygame
from settings import *


class Player:
    def __init__(self):
        self.normal_width = 44
        self.normal_height = 64
        self.crouch_height = 36

        self.x = 120
        self.rect = pygame.Rect(
            self.x,
            GROUND_Y - self.normal_height,
            self.normal_width,
            self.normal_height,
        )

        self.velocity_y = 0.0
        self.gravity = 0.85
        self.jump_strength = -15.5
        self.on_ground = True
        self.is_crouching = False

        # Анимация (заглушки кадров, пока нет спрайтов)
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.anim_speed = 0.12  # секунд на кадр

        # Опционально: если позже загрузишь спрайты в self.sprites
        self.sprites = {}

    def jump(self):
        if self.on_ground:
            self.velocity_y = self.jump_strength
            self.on_ground = False
            self.crouch(False)

def crouch(self, is_down):
    self.is_crouching = is_down
    bottom = self.rect.bottom

    if is_down and self.on_ground:
        self.rect.height = self.crouch_height
    else:
        self.rect.height = self.normal_height

    self.rect.bottom = bottom

    def animate(self, dt=1 / 60):
        if not self.on_ground:
            self.anim_frame = 0
            return

        self.anim_timer += dt
        if self.anim_timer >= self.anim_speed:
            self.anim_timer = 0.0
            self.anim_frame = (self.anim_frame + 1) % 4

    def update(self, dt=1 / 60):
        # Гравитация и движение по Y
        self.velocity_y += self.gravity
        self.rect.y += int(self.velocity_y)

        # Приземление
        if self.rect.bottom >= GROUND_Y:
            self.rect.bottom = GROUND_Y
            self.velocity_y = 0.0
            self.on_ground = True
        else:
            self.on_ground = False

        # Если отпустили приседание в воздухе — вернуть нормальную высоту
        if not self.is_crouching and self.rect.height != self.normal_height:
            bottom = self.rect.bottom
            self.rect.height = self.normal_height
            self.rect.bottom = min(bottom, GROUND_Y)

        self.animate(dt)

    def draw(self, screen):
        # Сначала прямоугольник (с лёгким сдвигом оттенка по кадрам анимации)
        if not self.on_ground:
            color = (70, 130, 220)      # прыжок
        elif self.is_crouching:
            color = (45, 95, 170)       # присед
        else:
            palette = [
                (30, 110, 200),
                (40, 125, 215),
                (50, 140, 225),
                (40, 125, 215),
            ]
            color = palette[self.anim_frame]

        pygame.draw.rect(screen, color, self.rect, border_radius=6)

        # Заготовка под спрайты (когда добавишь картинки в self.sprites)
        # state = "jump" if not self.on_ground else ("crouch" if self.is_crouching else "run")
        # sprite = self.sprites.get(state)
        # if sprite:
        #     screen.blit(sprite, self.rect.topleft)


# --- Временная проверка (перед слиянием в общий проект удалите этот блок) ---
if __name__ == "__main__":
    pygame.init()
    width = globals().get("WIDTH", 800)
    height = globals().get("HEIGHT", 450)
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Player Test - Winter Runner")
    clock = pygame.time.Clock()

    player = Player()
    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                player.jump()

        keys = pygame.key.get_pressed()
        player.crouch(keys[pygame.K_DOWN] or keys[pygame.K_s])

        player.update(dt)

        screen.fill((220, 235, 245))
        pygame.draw.line(screen, (90, 110, 130), (0, GROUND_Y), (width, GROUND_Y), 3)
        player.draw(screen)
        pygame.display.flip()

    pygame.quit()
