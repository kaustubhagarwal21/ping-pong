# game/game_engine.py
import os
import random
import pygame
from pygame.math import Vector2 as V2
from .paddle import Paddle
from .ball import Ball

WHITE = (240, 240, 240)

class GameEngine:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height

        # Fonts & (optional) audio
        pygame.font.init()
        self.font_big = pygame.font.SysFont(None, 56)
        self.font_sm  = pygame.font.SysFont(None, 28)
        self._init_audio()

        # Match settings
        self.target_score = 5            # default = first to 5 (best of 9)
        self.state = "playing"           # "playing" | "gameover"

        self.reset(self.target_score)

        # latch to avoid repeating selections in gameover state
        self._key_latch = set()

    # ---------- init / assets ----------
    def _init_audio(self):
        self.snd_paddle = None
        self.snd_wall = None
        self.snd_score = None
        try:
            if not pygame.mixer.get_init():
                # if main.py didn't pre_init, try a safe init here
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

            self.snd_paddle = self._try_sound("paddle.wav")
            self.snd_wall   = self._try_sound("wall.wav")
            self.snd_score  = self._try_sound("score.wav")

            # reasonable default volumes
            if self.snd_paddle: self.snd_paddle.set_volume(0.7)
            if self.snd_wall:   self.snd_wall.set_volume(0.6)
            if self.snd_score:  self.snd_score.set_volume(0.8)

        except Exception:
            # sound is optional; ignore errors
            pass

    def _try_sound(self, filename):
        for path in (filename, os.path.join("assets", filename)):
            if os.path.exists(path):
                try:
                    return pygame.mixer.Sound(path)
                except Exception:
                    return None
        return None

    def _play(self, sound):
        if sound:
            try:
                sound.play()
            except Exception:
                pass

    # ---------- lifecycle ----------
    def reset(self, target_score: int | None = None):
        if target_score is not None:
            self.target_score = target_score

        # Entities
        self.paddle_w, self.paddle_h = 10, 100
        self.player = Paddle(10, self.height // 2 - 50, self.paddle_w, self.paddle_h)
        self.ai     = Paddle(self.width - 20, self.height // 2 - 50, self.paddle_w, self.paddle_h)

        self.ball = Ball(self.width // 2, self.height // 2, 7, 7, self.width, self.height)

        # Scores and serve
        self.player_score = 0
        self.ai_score = 0
        self.serve_timer = 0.8
        self.serve_dir = random.choice([-1, 1])
        self.state = "playing"

    # ---------- input ----------
    def handle_input(self):
        keys = pygame.key.get_pressed()

        # 🔈 TEMP: sound test keys (hold 1/2/3 to hear sounds)
        if keys[pygame.K_1]:
            self._play(self.snd_paddle)
        if keys[pygame.K_2]:
            self._play(self.snd_wall)
        if keys[pygame.K_3]:
            self._play(self.snd_score)

        # Player controls (W/S)
        move_dir = (keys[pygame.K_s] - keys[pygame.K_w])  # -1/0/1
        self.player.input_dir = move_dir

        # Game Over: best-of selection (3/5/7)
        if self.state == "gameover":
            # latch to avoid multiple resets per key hold
            for k, val in ((pygame.K_3, 2), (pygame.K_5, 3), (pygame.K_7, 4)):
                if keys[k]:
                    if k not in self._key_latch:
                        self._key_latch.add(k)
                        self.reset(val)  # best of 3/5/7 => first to 2/3/4
                else:
                    self._key_latch.discard(k)

    # ---------- update ----------
    def update(self, dt: float):
        if self.state == "gameover":
            return

        # Move paddles (player + AI)
        self.player.update(dt, self.height)

        # Simple AI: track ball with capped speed
        target = self.ball.rect().centery
        if abs(target - self.ai.rect().centery) > 6:
            self.ai.input_dir = 1 if target > self.ai.rect().centery else -1
        else:
            self.ai.input_dir = 0
        self.ai.update(dt, self.height, ai_multiplier=0.92)

        # Serve delay
        if self.serve_timer > 0:
            self.serve_timer -= dt
            if self.serve_timer <= 0:
                self.ball.velocity = V2(420 * self.serve_dir, 0).rotate(random.uniform(-12, 12))
            return

        # Update ball (stores previous pos internally)
        self.ball.update(dt)

        # Wall bounce (top/bottom)
        if self.ball.rect().top <= 0 or self.ball.rect().bottom >= self.height:
            self.ball.velocity.y *= -1
            # clamp inside
            self.ball.pos.y = max(self.ball.height / 2,
                                  min(self.height - self.ball.height / 2, self.ball.pos.y))
            self._play(self.snd_wall)

        # Robust paddle collision (swept)
        if self.ball.velocity.x < 0:
            self._swept_paddle_bounce(self.player, to_right=False)
            self._swept_paddle_bounce(self.ai, to_right=True)
        else:
            self._swept_paddle_bounce(self.ai, to_right=True)
            self._swept_paddle_bounce(self.player, to_right=False)

        # Scoring
        if self.ball.rect().left <= 0:
            self.ai_score += 1
            self._play(self.snd_score)
            self._check_game_over_or_serve(next_dir=1)
        elif self.ball.rect().right >= self.width:
            self.player_score += 1
            self._play(self.snd_score)
            self._check_game_over_or_serve(next_dir=-1)

    def _swept_paddle_bounce(self, paddle: Paddle, to_right: bool):
        """
        Prevent tunneling: cast a segment from previous -> current center
        vs an expanded paddle rect. If we hit, place the ball at the edge and reflect X.
        """
        expanded = paddle.rect().inflate(self.ball.width, self.ball.height)
        p0 = (round(self.ball.prev_pos.x), round(self.ball.prev_pos.y))
        p1 = (round(self.ball.pos.x), round(self.ball.pos.y))
        hit = expanded.clipline(p0, p1)
        if not hit:
            return False

        # Place the ball just outside the paddle
        if to_right:
            self.ball.pos.x = paddle.rect().left - self.ball.width / 2
        else:
            self.ball.pos.x = paddle.rect().right + self.ball.width / 2

        # Reflect X and add spin (contact offset + paddle velocity)
        self.ball.velocity.x *= -1
        offset = (self.ball.rect().centery - paddle.rect().centery) / (paddle.height / 2)  # -1..1
        pad_vel = paddle.current_speed
        self.ball.velocity.y = (self.ball.velocity.y * 0.25) + (offset * 0.75 * abs(self.ball.velocity.x)) + (0.15 * pad_vel)

        # Gentle acceleration with cap
        speed = min(self.ball.velocity.length() * 1.04, 900.0)
        if speed > 0:
            self.ball.velocity.scale_to_length(speed)

        self._play(self.snd_paddle)
        return True

    def _check_game_over_or_serve(self, next_dir: int):
        if self.player_score >= self.target_score or self.ai_score >= self.target_score:
            self.state = "gameover"
            self.ball.velocity.update(0, 0)
            return

        # reset to center and delay serve
        self.serve_dir = next_dir
        self.ball.reset(center_only=True)
        self.serve_timer = 0.8

    # ---------- render ----------
    def render(self, screen: pygame.Surface, paused: bool = False):
        # center dashed line
        for y in range(0, self.height, 24):
            pygame.draw.rect(screen, WHITE, (self.width//2 - 2, y + 6, 4, 12), border_radius=2)

        # paddles & ball
        pygame.draw.rect(screen, WHITE, self.player.rect(), border_radius=3)
        pygame.draw.rect(screen, WHITE, self.ai.rect(), border_radius=3)
        pygame.draw.ellipse(screen, WHITE, self.ball.rect())

        # score
        p_txt = self.font_big.render(str(self.player_score), True, WHITE)
        a_txt = self.font_big.render(str(self.ai_score), True, WHITE)
        screen.blit(p_txt, (self.width * 0.25 - p_txt.get_width()/2, 20))
        screen.blit(a_txt, (self.width * 0.75 - a_txt.get_width()/2, 20))

        # prompts
        if paused and self.state == "playing":
            self._draw_center_text(screen, "PAUSED", 0.60)
        elif self.serve_timer > 0 and self.state == "playing":
            self._draw_center_text(screen, "GET READY", 0.60)

        if self.state == "gameover":
            winner = "Player" if self.player_score > self.ai_score else "AI"
            self._draw_center_text(screen, f"{winner} Wins!", 0.40)
            self._draw_center_text(screen, "Press 3 / 5 / 7 for Best of 3 / 5 / 7", 0.55, small=True)
            self._draw_center_text(screen, "Press ESC to Exit", 0.63, small=True)

    def _draw_center_text(self, surf, text, y_factor=0.5, small=False):
        font = self.font_sm if small else self.font_big
        t = font.render(text, True, WHITE)
        surf.blit(t, (self.width/2 - t.get_width()/2, int(self.height * y_factor)))
