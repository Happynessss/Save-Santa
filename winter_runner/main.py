# main.py | Отвечает: УЧАСТНИК 1 (цикл игры и сборка)
# Запуск: python main.py

# TODO: import pygame, random, sys
# TODO: from settings import *
# TODO: from player import Player
# TODO: from objects import Obstacle, Gift, Background
# TODO: from collisions import check_collision, collect_gifts
# TODO: from ui import draw_score, draw_start_screen, draw_game_over

# def reset_game():
#     TODO: вернуть словарь: player, obstacles [], gifts [], score 0,
#           obstacle_timer, gift_timer

# def update_spawns(game):
#     TODO: уменьшать таймеры
#     TODO: таймер вышел -> добавить Obstacle / Gift, задать случайный новый
#     TODO: подарок не должен появляться внутри снеговика

# def main():
#     TODO: pygame.init(), окно, clock, font
#     TODO: button_rect, background, game = reset_game(), state = "start"
#     TODO: цикл while:
#         TODO: события: выход; клик Start / Restart; пробел -> прыжок
#         TODO: если state == "play":
#               update у фона, игрока, препятствий, подарков
#               update_spawns(game)
#               убрать объекты за экраном
#               game["score"] += collect_gifts(...)
#               check_collision(...) -> state = "game_over"
#         TODO: отрисовка: фон, подарки, препятствия, игрок, счет
#         TODO: экран Start или Game Over поверх
#         TODO: pygame.display.flip(), clock.tick(FPS)

# TODO: if __name__ == "__main__": main()
