import traceback
import pygame
from gameplay import Experiment
from interface import Controls
from renderer import draw_scene
from integration import load, PRESETS, TARGET_M


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Impact Lab")
    clock = pygame.time.Clock()
    try:
        names, factory, hint = load()
    except Exception:
        traceback.print_exc()
        names, factory, hint = PRESETS, None, "Проверь формат модулей. Подробности в консоли."
    game = Experiment(factory, TARGET_M, hint)
    ui = Controls(names)
    font = pygame.font.SysFont("arial", 19)
    title = pygame.font.SysFont("arial", 28, bold=True)
    while True:
        elapsed = clock.tick(60) / 1000
        previous = game.model
        active = game.state == "running"
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                pygame.quit()
                return
            ui.handle(event, game)
        if active and previous is game.model:
            game.update(elapsed)
        screen.fill((14, 22, 35))
        draw_scene(screen, game, font, title, ui)
        ui.draw(screen, game, font, title)
        pygame.display.flip()


if __name__ == "__main__":
    main()
