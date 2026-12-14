from math import ceil, hypot, isfinite

from deformation import plastic_length, spring_force


DEFAULT_BALL_MASS = 0.40


class PanelModel:
    dt = 0.001
    node_mass = 0.08
    contact_k = 4200.0
    limit = 30.0

    def __init__(self, preset, speed, radius, ball_mass):
        self.ball_mass = float(ball_mass)
        if not isfinite(self.ball_mass) or not 0.05 <= self.ball_mass <= 0.50:
            raise ValueError("Ball mass must be between 0.05 and 0.50 kg")
        self.k = float(preset["k"])
        self.c = float(preset["c"])
        self.yield_strain = float(preset.get("yield_strain", 0.05))
        self.plastic_rate = float(preset.get("plastic_rate", 0.0))
        values = (self.k, self.c, self.yield_strain, self.plastic_rate, speed, radius)
        if not all(isfinite(x) and x >= 0 for x in values):
            raise ValueError("Material and launch values must be finite and nonnegative")
        if not (0 < self.k <= 3000 and self.c <= 12 and 0 <= speed <= 10
                and 0.13 <= radius <= 0.40):
            raise ValueError("Parameters are outside the tested model range")

        self.original = []
        self.edges = []
        self.fixed = set()
        self.measured = []
        for row in range(9):
            for col in range(4):
                i = len(self.original)
                self.original.append((3.4 + col * 0.2, 0.5 + row * 0.25))
                if row in (0, 8):
                    self.fixed.add(i)
                if 2 <= row <= 6:
                    self.measured.append(i)
                if col:
                    self.edges.append((i - 1, i))
                if row:
                    self.edges.append((i - 4, i))
                if row and col:
                    self.edges.extend(((i - 5, i), (i - 4, i - 1)))

        self.positions = [list(p) for p in self.original]
        self.velocities = [[0.0, 0.0] for _ in self.original]
        self.original_lengths = [hypot(self.original[j][0] - self.original[i][0],
                                       self.original[j][1] - self.original[i][1])
                                 for i, j in self.edges]
        self.rest_lengths = self.original_lengths.copy()
        self.ball = [0.7, 1.5]
        self.ball_velocity = [float(speed), 0.0]
        self.radius = radius
        self.initial_energy = self.ball_mass * speed ** 2 / 2
        self.t = 0.0
        self.D = 0.0
        self.D_max = 0.0
        self.D_residual = None
        self.max_speed = 0.0
        self.contact = False
        self.had_contact = False
        self.quiet_time = 0.0
        self.settled = False
        self.timed_out = False

    def step(self, dt):
        if not isfinite(dt) or dt <= 0:
            raise ValueError("Positive time step required")
        count = ceil(dt / self.dt)
        for _ in range(count):
            if self.settled or self.timed_out:
                break
            self.advance(dt / count)

    def advance(self, dt):
        forces = [[0.0, 0.0] for _ in self.positions]
        for n, (i, j) in enumerate(self.edges):
            rest = self.rest_lengths[n]
            fx, fy, length = spring_force(self.positions[i], self.positions[j],
                                           self.velocities[i], self.velocities[j],
                                           rest, self.k, self.c)
            forces[i][0] += fx
            forces[i][1] += fy
            forces[j][0] -= fx
            forces[j][1] -= fy
            if self.plastic_rate and length > 1e-12:
                self.rest_lengths[n] = plastic_length(length, rest, self.original_lengths[n],
                                                      self.yield_strain, self.plastic_rate, dt)

        ball_force = [0.0, 0.0]
        self.contact = False
        for i, (x, y) in enumerate(self.positions):
            dx, dy = x - self.ball[0], y - self.ball[1]
            distance = hypot(dx, dy)
            if distance < self.radius:
                self.contact = True
                nx, ny = (dx / distance, dy / distance) if distance > 1e-12 else (1.0, 0.0)
                strength = self.contact_k * (self.radius - distance)
                fx, fy = strength * nx, strength * ny
                forces[i][0] += fx
                forces[i][1] += fy
                ball_force[0] -= fx
                ball_force[1] -= fy

        self.max_speed = 0.0
        for i, (position, velocity) in enumerate(zip(self.positions, self.velocities)):
            if i in self.fixed:
                continue
            for axis in (0, 1):
                velocity[axis] += forces[i][axis] * dt / self.node_mass
                position[axis] += velocity[axis] * dt
            self.max_speed = max(self.max_speed, hypot(*velocity))

        for axis in (0, 1):
            self.ball_velocity[axis] += ball_force[axis] * dt / self.ball_mass
            self.ball[axis] += self.ball_velocity[axis] * dt

        self.t += dt
        previous = self.D
        self.D = max(0.0, max(self.positions[i][0] - self.original[i][0]
                              for i in self.measured))
        self.D_max = max(self.D_max, self.D)
        self.had_contact = self.had_contact or self.contact
        if (self.had_contact and not self.contact and self.max_speed < 0.005
                and abs(self.D - previous) / dt < 0.005):
            self.quiet_time += dt
        else:
            self.quiet_time = 0.0

        if self.quiet_time >= 0.30:
            self.settled = True
            self.D_residual = self.D
        elif self.t >= self.limit - 1e-10:
            self.timed_out = True

    def snapshot(self):
        return {
            "positions": [tuple(p) for p in self.positions],
            "edges": self.edges.copy(),
            "fixed": sorted(self.fixed),
            "ball": tuple(self.ball),
            "radius": self.radius,
            "t": self.t,
            "D": self.D,
            "D_max": self.D_max,
            "D_residual": self.D_residual,
            "max_speed": self.max_speed,
            "contact": self.contact,
            "had_contact": self.had_contact,
            "settled": self.settled,
            "timed_out": self.timed_out,
            "ball_mass": self.ball_mass,
            "initial_energy": self.initial_energy,
            "ball_energy": self.ball_mass * hypot(*self.ball_velocity) ** 2 / 2,
        }


def create_model(preset, speed, radius=None, *, ball_mass=DEFAULT_BALL_MASS):
    if radius is None:
        radius = float(preset.get("radius", 0.18))
    return PanelModel(preset, float(speed), float(radius), ball_mass)
