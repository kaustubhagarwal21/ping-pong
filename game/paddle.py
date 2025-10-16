# game/paddle.py
import pygame

class Paddle:
    def __init__(self, x, y, width, height):
        self.x = float(x)
        self.y = float(y)
        self.width = width
        self.height = height
        self.speed = 420.0           # px/sec
        self.input_dir = 0           # -1/0/1 from input or AI
        self.current_speed = 0.0     # actual vy for spin

    def update(self, dt: float, screen_height: int, ai_multiplier: float = 1.0):
        self.current_speed = self.input_dir * self.speed * ai_multiplier
        self.y += self.current_speed * dt
        # clamp to screen
        self.y = max(0.0, min(self.y, screen_height - self.height))

    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)
