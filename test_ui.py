import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import unittest
from unittest.mock import patch
import pygame
import main
from gameplay import Experiment, preview
from integration import door_open


class Fixture:
    """Только для проверки состояний интерфейса."""
    dt = 0.01

    def __init__(self, material, speed):
        self.n = 0

    def step(self, dt):
        self.n += 1

    def snapshot(self):
        return dict(preview(), t=self.n*self.dt, D=self.n/1000,
                    contact=self.n == 2, settled=self.n != 2)


class Tests(unittest.TestCase):
    def test_window(self):
        quit_event = pygame.event.Event(pygame.QUIT)
        with patch.object(pygame.event, "get", side_effect=[[], [quit_event]]):
            main.main()

    def test_controls(self):
        ui = main.Controls(main.PRESETS)
        g = Experiment(None, None)
        def click(pos):
            for event in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                ui.handle(pygame.event.Event(event, pos=pos, button=1), g)
        click(ui.material.center)
        click((ui.slider.left + 12, ui.slider.centery))
        self.assertEqual(ui.index, 1)
        self.assertNotEqual(ui.speed, 5)
        click(ui.start.center)
        self.assertEqual(g.state, "ready")
        click(ui.reset.center)
        self.assertEqual((ui.index, ui.speed), (0, 5))

    def test_new_run_keeps_settings(self):
        ui = main.Controls(main.PRESETS)
        game = Experiment(Fixture, (0.002, 0.003))
        ui.index, ui.speed = 1, 7.3
        def click(pos):
            for event in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                ui.handle(pygame.event.Event(event, pos=pos, button=1), game)
        for state in ("running", "paused", "done"):
            click(ui.start.center)
            if state == "paused":
                click(ui.pause.center)
            if state == "done":
                game.update(0.05)
            click(ui.reset.center)
            self.assertEqual(game.state, state)
            click(ui.restart.center)
            self.assertEqual((game.state, ui.index, ui.speed), ("ready", 1, 7.3))
            self.assertFalse(game.history)
            self.assertFalse(game.door_open)
        click(ui.start.center)
        game.update(0.05)
        click(ui.slider.center)
        self.assertEqual((game.state, ui.index, ui.speed), ("ready", 1, 5))
        click(ui.reset.center)
        self.assertEqual(ui.index, 0)

    def test_cycle(self):
        for fps in (30, 60, 120):
            g = Experiment(Fixture, (0.002, 0.003))
            g.start("test", 5)
            g.update(0.01)
            self.assertIsNone(g.residual)
            g.pause()
            g.update(0.1)
            self.assertEqual(g.model.n, 1)
            g.pause()
            for _ in range(10):
                g.update(1/fps)
            self.assertTrue(g.door_open)
            self.assertEqual(g.residual, 0.003)
            g.reset()
            self.assertFalse(g.door_open)
            self.assertFalse(g.history)

    def test_timeout(self):
        g = Experiment(Fixture, None)
        g.start("test", 5)
        g.model.n = 3000
        g.update(0.01)
        self.assertEqual(g.state, "done")
        self.assertIsNone(g.residual)

    def test_front_profile(self):
        from renderer import row_depths, dent_image, MINT
        original = [(0, 0), (0, 1), (1, 1), (0, 2)]
        current = [(-0.1, 0), (0.25, 1), (1.125, 1), (0, 2)]
        depths = row_depths(original, current)
        self.assertEqual(depths, (0, 0.25, 0))
        flat = dent_image(row_depths(original, original), MINT)
        dent = dent_image(depths, MINT)
        self.assertLess(dent.get_at((59, 59)).g, flat.get_at((59, 59)).g)
        self.assertEqual(dent.get_at((59, 0)), flat.get_at((59, 0)))

    def test_team_materials_and_gate(self):
        names, factory, hint = main.load()
        self.assertEqual(main.TARGET_M, (0.040, 0.060))
        game = Experiment(factory, main.TARGET_M, hint)
        for name, speed, expected_mm, opened in (
            ("Пластилиноподобный", 3, 44.3, True),
            ("Металлоподобный", 8, 54.9, True),
            ("Резиноподобный", 5, 0.02, False),
            ("Пластилиноподобный", 5, 112.2, False),
        ):
            with self.subTest(name=name, speed=speed):
                self.assertIn(name, names)
                game.reset()
                self.assertFalse(game.door_open)
                game.start(name, speed)
                for _ in range(310):
                    if game.state != "running":
                        break
                    self.assertFalse(game.door_open)
                    game.update(0.1)
                self.assertEqual(game.state, "done")
                self.assertTrue(game.model.settled)
                self.assertAlmostEqual(game.residual * 1000, expected_mm, delta=0.1)
                self.assertEqual(game.door_open, opened)

    def test_bounds(self):
        for x in (1, 2):
            self.assertTrue(door_open(x, (1, 2)))
        for x in (0, 3, None):
            self.assertFalse(door_open(x, (1, 2)))
        self.assertFalse(door_open(1, None))
