import unittest

from deformation import plastic_length, spring_force
from integration import load
from materials import MATERIALS
from gameplay import Experiment
from physics import create_model


rubber = MATERIALS["Резиноподобный"]
clay = MATERIALS["Пластилиноподобный"]
metal = MATERIALS["Металлоподобный"]


def run_case(preset, speed, radius=0.18, dt=0.001, ball_mass=0.20):
    model = create_model(preset, speed, radius, ball_mass=ball_mass)
    for _ in range(round(30 / dt) + 1):
        model.step(dt)
        if model.settled or model.timed_out:
            break
    return model


class PhysicsTests(unittest.TestCase):
    def test_one_spring(self):
        fx, fy, length = spring_force((0, 0), (1.1, 0), (0, 0), (0, 0), 1, 100, 2)
        self.assertAlmostEqual(fx, 10)
        self.assertEqual(fy, 0)
        self.assertAlmostEqual(1.1 - fx * 0.01 ** 2, 1.099)
        self.assertAlmostEqual(plastic_length(1.2, 1, 1, 0.1, 20, 0.01), 1.02)
        self.assertAlmostEqual(plastic_length(0.8, 1, 1, 0.1, 20, 0.01), 0.98)

    def test_materials_and_fixed_nodes(self):
        elastic = run_case(rubber, 5)
        plastic = run_case(clay, 5)
        stiff = run_case(metal, 5)
        for model in (elastic, plastic, stiff):
            self.assertTrue(model.had_contact and model.settled)
            self.assertFalse(model.contact or model.timed_out)
            self.assertGreater(model.D_max, model.D_residual)
            for i in model.fixed:
                self.assertEqual(tuple(model.positions[i]), model.original[i])
        self.assertLess(elastic.D_residual, 0.002)
        self.assertGreater(plastic.D_residual, 0.005)

    def test_radius_and_step_at_high_speed(self):
        a = run_case(clay, 10, 0.13)
        b = run_case(clay, 10, 0.35)
        fine = run_case(clay, 10, 0.35, 0.0005)
        self.assertTrue(all(model.had_contact and model.settled for model in (a, b, fine)))
        self.assertGreater(abs(a.D_max - b.D_max), 0.002)
        self.assertAlmostEqual(b.D_max, fine.D_max, delta=0.005)
        self.assertAlmostEqual(b.D_residual, fine.D_residual, delta=0.005)

    def test_ball_mass(self):
        _, factory, _ = load()
        self.assertEqual(create_model(clay, 5).snapshot()["ball_mass"], 0.40)
        self.assertEqual(factory("Пластилиноподобный", 5).snapshot()["ball_mass"], 0.40)
        light = run_case(clay, 5, ball_mass=0.20)
        heavy = run_case(clay, 5, ball_mass=0.40)
        self.assertTrue(light.settled and heavy.settled)
        self.assertAlmostEqual(light.initial_energy, 2.5)
        self.assertAlmostEqual(heavy.initial_energy, 5.0)
        self.assertEqual(heavy.snapshot()["ball_mass"], 0.40)
        self.assertGreater(heavy.D_max, light.D_max)
        with self.assertRaises(ValueError):
            create_model(clay, 5, ball_mass=0)

    def test_no_contact(self):
        model = run_case(rubber, 0)
        self.assertFalse(model.had_contact or model.settled)
        self.assertTrue(model.timed_out)
        self.assertIsNone(model.D_residual)

    def test_actual_gameplay(self):
        game = Experiment(lambda _name, speed: create_model(clay, speed), None)
        game.start("Пластилиноподобный", 5)
        for _ in range(1200):
            game.update(1 / 60)
            if game.state != "running":
                break
        self.assertEqual(game.state, "done")
        self.assertTrue(game.had_contact)
        self.assertEqual(game.residual, game.frame["D"])
        self.assertFalse(game.door_open)
