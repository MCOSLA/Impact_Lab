from physics import DEFAULT_BALL_MASS, create_model


DEMO_PRESETS = {
    "Резиноподобный (демо)": dict(k=135, c=2.2, yield_strain=0.1, plastic_rate=0),
    "Пластилиноподобный (демо)": dict(k=160, c=2.2, yield_strain=0.025, plastic_rate=45),
    "Металлоподобный (демо)": dict(k=500, c=3, yield_strain=0.07, plastic_rate=20),
}


def demo_load(ball_mass=DEFAULT_BALL_MASS):
    def factory(name, speed):
        return create_model(DEMO_PRESETS[name], speed, ball_mass=ball_mass)

    return tuple(DEMO_PRESETS), factory, "Пробные параметры, не результаты калибровки"


if __name__ == "__main__":
    import argparse
    import main

    parser = argparse.ArgumentParser()
    parser.add_argument("--mass", type=float, default=DEFAULT_BALL_MASS, help="ball mass in kg (0.05 to 0.50)")
    args = parser.parse_args()
    if not 0.05 <= args.mass <= 0.50:
        parser.error("--mass must be between 0.05 and 0.50 kg")
    main.load = lambda: demo_load(args.mass)
    main.main()
