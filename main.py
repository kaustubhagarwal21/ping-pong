import pygame

# 🔊 Initialize Sound System FIRST (before pygame.init)
pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
pygame.init()

from game.game_engine import GameEngine


pygame.init()

WIDTH, HEIGHT = 800, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ping Pong - Pygame Version")

BLACK = (0, 0, 0)
clock = pygame.time.Clock()
FPS = 60

engine = GameEngine(WIDTH, HEIGHT)

def main():
    running = True
    paused = False

    while running:
        dt = clock.tick(FPS) / 1000.0  # <-- IMPORTANT (Time per frame)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused  # Pause toggle
                elif event.key == pygame.K_r:
                    engine.reset()       # Reset Game

        if not paused:
            engine.handle_input()
            engine.update(dt)

        SCREEN.fill(BLACK)
        engine.render(SCREEN, paused)
        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
