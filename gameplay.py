import traceback

from integration import LIMIT_S, MAX_SPEED, check_frame, door_open


def preview():
    """Статическая сетка для предпросмотра до подключения физики."""
    points, edges, fixed = [], [], []
    for row in range(9):
        for col in range(4):
            i = len(points)
            points.append((3.4 + col * 0.2, 0.5 + row * 0.25))
            if row in (0, 8):
                fixed.append(i)
            if col:
                edges.append((i - 1, i))
            if row:
                edges.append((i - 4, i))
            if row and col:
                edges.extend([(i - 5, i), (i - 4, i - 1)])
    return dict(positions=points, edges=edges, fixed=fixed,
                ball=(0.7, 1.5), radius=0.18, t=0.0, D=0.0)


class Experiment:
    def __init__(self, factory, target, hint="Предпросмотр"):
        self.factory = factory
        self.target = target
        self.hint = hint
        self.reset()

    def reset(self):
        self.model = None
        self.frame = preview()
        self.original = self.frame["positions"].copy()
        self.state = "ready"
        self.peak = 0.0
        self.residual = None
        self.door_open = False
        self.had_contact = False
        self.message = self.hint
        self.accumulator = 0.0
        self.history = []

    def fail(self):
        traceback.print_exc()
        self.reset()
        self.state = "error"
        self.message = "Ошибка данных модели. Подробности в консоли. Нажми «Новый опыт»."

    def start(self, material, speed):
        if self.state != "ready" or self.factory is None:
            return
        if not 0 < speed <= MAX_SPEED:
            self.message = "Для запуска выбери скорость выше нуля"
            return
        try:
            self.model = self.factory(material, speed)
            self.dt = float(self.model.dt)
            if not 0 < self.dt <= 1:
                raise ValueError("Некорректный шаг времени")
            self.frame = check_frame(self.model.snapshot())
            self.original = [tuple(p) for p in self.frame["positions"]]
            self.state = "running"
            self.message = "Эксперимент идёт"
            self.record()
        except Exception:
            self.fail()

    def pause(self):
        if self.state == "running":
            self.state = "paused"
            self.message = "Пауза"
        elif self.state == "paused":
            self.state = "running"
            self.message = "Эксперимент идёт"

    def record(self):
        t, d = self.frame["t"], self.frame["D"]
        self.peak = max(self.peak, d)
        if not self.history or t - self.history[-1][0] >= 0.02 or self.state == "done":
            self.history.append((t, d))

    def update(self, seconds):
        if self.state != "running":
            return
        self.accumulator += min(seconds, 0.1)
        try:
            # Ограничиваем работу за кадр, чтобы окно отвечало на события.
            for _ in range(500):
                if self.accumulator + 1e-12 < self.dt:
                    break
                before = self.frame["t"]
                self.model.step(self.dt)
                self.accumulator -= self.dt
                self.frame = f = check_frame(self.model.snapshot())
                if f["t"] <= before:
                    raise ValueError("Время модели не растёт")
                self.had_contact = self.had_contact or bool(f["contact"])
                if self.had_contact and not f["contact"] and f["settled"]:
                    self.finish(f["D"])
                elif f.get("timed_out") or f["t"] >= LIMIT_S:
                    self.state = "done"
                    self.message = "Нет результата. " + (
                        "Колебания не затихли." if self.had_contact else "Контакта не было.")
                elif self.had_contact:
                    self.message = "Контакт" if f["contact"] else "Ждём затухания"
                self.record()
                if self.state != "running":
                    break
        except Exception:
            self.fail()

    def finish(self, deformation):
        self.state = "done"
        self.residual = deformation
        self.door_open = door_open(deformation, self.target)
        if self.target is None:
            self.message = "Деформация измерена. Целевой диапазон пока не задан."
        elif self.door_open:
            self.message = "Шлюз открыт! Остаточный прогиб попал в цель."
        elif deformation < self.target[0]:
            self.message = "Прогиб меньше цели. Увеличь скорость или смени материал."
        else:
            self.message = "Прогиб больше цели. Уменьши скорость или смени материал."
