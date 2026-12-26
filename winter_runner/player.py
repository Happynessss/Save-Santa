import pygame
from assets import player_frame
from settings import FPS, GRAVITY, GROUND_Y, JUMP_SPEED


class Player:
    def __init__(self):
        self.normal_height = 64
        self.crouch_height = 34
        self.rect = pygame.Rect(
            120, GROUND_Y - self.normal_height, 44, self.normal_height
        )
        self.y = float(self.rect.y)
        self.velocity_y = 0.0
        self.on_ground = True
        self.is_crouching = False
        self.dead = False
        self.anim_timer = 0.0
        self.frames = {index: player_frame(index) for index in range(1, 6)}

    def jump(self):
        if self.on_ground and not self.dead:
            self.crouch(False)
            self.velocity_y = JUMP_SPEED
            self.on_ground = False

    def crouch(self, is_down):
        self.is_crouching = bool(is_down) and self.on_ground and not self.dead
        height = self.crouch_height if self.is_crouching else self.normal_height
        if self.rect.height != height:
            bottom = self.y + self.rect.height
            self.rect.height = height
            self.y = bottom - height
            self.rect.y = round(self.y)

    def update(self, dt=1 / FPS):
        self.velocity_y += GRAVITY
        self.y += self.velocity_y
        self.rect.y = round(self.y)
        if self.rect.bottom >= GROUND_Y:
            self.rect.bottom = GROUND_Y
            self.y = float(self.rect.y)
            self.velocity_y = 0.0
            self.on_ground = True
        self.anim_timer += dt

    def draw(self, screen):
        if self.dead:
            frame = 1
        elif self.is_crouching:
            frame = 2
        elif not self.on_ground:
            frame = 5
        else:
            frame = 3 + int(self.anim_timer * 9) % 2
        image = self.frames[frame]
        screen.blit(
            image, image.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 2))
        )
