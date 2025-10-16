# game/ball.py
import pygame
from pygame.math import Vector2 as V2
import random

class Ball:
    def __init__(self, x, y, width, height, screen_width, screen_height):
        self.original_x = x
        self.original_y = y
        self.width = width
        self.height = height
        self.screen_width = screen_width
        self.screen_height = screen_height

        # continuous position (floats) + previous position
        self.pos = V2(x, y)
        self.prev_pos = self.pos.copy()
        self.velocity = V2(0, 0)  # set on serve by engine

    def update(self, dt: float):
        self.prev_pos = self.pos.copy()
        self.pos += self.velocity * dt

    def reset(self, center_only=False):
        # Center ball; if not center-only, also reverse direction and randomize vertical vel
        self.pos.update(self.original_x, self.original_y)
        if not center_only:
            # typical point reset
            if self.velocity.x == 0:
                self.velocity.x = random.choice([-420, 420])
            else:
                self.velocity.x *= -1
            self.velocity.y = random.uniform(-160, 160)

    # ---- helpers ----
    def rect(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, self.width, self.height)
        r.center = (round(self.pos.x), round(self.pos.y))
        return r

    def sync_rect(self):
        # called after snapping pos to an edge so rect matches
        pass  # rect() computes on the fly
