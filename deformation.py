from math import copysign, hypot


def plastic_length(length, rest, original, yield_strain, plastic_rate, dt):
    stretch = length - rest
    excess = max(0.0, abs(stretch) - yield_strain * rest)
    change = min(1.0, plastic_rate * dt) * copysign(excess, stretch)
    return min(1.6 * original, max(0.5 * original, rest + change))


def spring_force(a, b, va, vb, rest, k, c):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    if length <= 1e-12:
        return 0.0, 0.0, length
    nx, ny = dx / length, dy / length
    speed = (vb[0] - va[0]) * nx + (vb[1] - va[1]) * ny
    force = k * (length - rest) + c * speed
    return force * nx, force * ny, length
