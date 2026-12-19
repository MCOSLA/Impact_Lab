"""Единственное место подключения модулей команды."""
from importlib.util import find_spec
from math import isfinite

TARGET_M = (0.040, 0.060)  # Остаточный прогиб, м. Обе границы включены.
MAX_SPEED = 10.0
LIMIT_S = 30.0
PRESETS = ("Резиноподобный", "Пластилиноподобный", "Металлоподобный")


def load():
    if not find_spec("materials"):
        return PRESETS, None, "Ждём наборы материалов и физическую модель"
    from materials import MATERIALS
    names = tuple(MATERIALS)
    if not names or not all(isinstance(n, str) and n.strip() for n in names):
        raise ValueError("Нужны названия материалов")
    if not find_spec("physics"):
        return names, None, "Материалы подключены. Ждём физическую модель"
    from physics import create_model

    def factory(name, speed):
        return create_model(MATERIALS[name], speed)

    return names, factory, "Выбери материал и начальную скорость"


def check_frame(f):
    for key in ("t", "D", "radius"):
        if not isfinite(f[key]) or f[key] < 0:
            raise ValueError(key)
    points = f["positions"]
    if not len(points) or not f["radius"]:
        raise ValueError("Пустая сцена")
    for x, y in (*points, f["ball"]):
        if not (isfinite(x) and isfinite(y)):
            raise ValueError("Координаты")
    for i, j in f["edges"]:
        if min(i, j) < 0:
            raise ValueError("Индекс связи")
        points[i], points[j]
    return f


def door_open(residual, target):
    if target is None or residual is None:
        return False
    low, high = target
    if not 0 <= low <= high or not isfinite(high):
        raise ValueError("Неверные границы цели")
    return low <= residual <= high
