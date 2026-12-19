import pygame
from integration import MAX_SPEED
from renderer import label, box, PALETTE, MINT, INK, MUTED, GOLD

WHITE = (231, 238, 248)
TEAL = (90, 210, 220)


class Controls:
    def __init__(self, materials):
        self.materials = materials
        self.index = 0
        self.speed = 5.0
        self.dragging = False
        self.material = pygame.Rect(938, 117, 304, 65)
        self.slider = pygame.Rect(948, 253, 284, 28)
        self.start = pygame.Rect(938, 319, 304, 46)
        self.pause = pygame.Rect(938, 377, 146, 44)
        self.restart = pygame.Rect(1096, 377, 146, 44)
        self.reset = pygame.Rect(938, 661, 304, 38)

    def prepare(self, game):
        game.reset()
        self.dragging = False

    def set_speed(self, x):
        fraction = (x - self.slider.left) / self.slider.width
        self.speed = round(MAX_SPEED * max(0, min(1, fraction)), 1)

    def handle(self, event, game):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.dragging = False
            if game.state == "running":
                game.pause()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.prepare(game)
            elif event.key == pygame.K_SPACE:
                self.dragging = False
                if game.state == "ready":
                    game.start(self.materials[self.index], self.speed)
                else:
                    game.pause()
            elif game.state in ("ready", "done"):
                if game.state == "done" and event.key in (pygame.K_m, pygame.K_LEFT, pygame.K_RIGHT):
                    self.prepare(game)
                if event.key == pygame.K_m:
                    self.index = (self.index + 1) % len(self.materials)
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    delta = 0.1 if event.key == pygame.K_RIGHT else -0.1
                    self.speed = round(max(0, min(MAX_SPEED, self.speed + delta)), 1)
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        if event.type == pygame.MOUSEMOTION and self.dragging and game.state == 'ready':
            self.set_speed(event.pos[0])
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return

        pos = event.pos
        if game.state == "done" and (self.material.collidepoint(pos) or self.slider.collidepoint(pos)):
            self.prepare(game)
        if self.restart.collidepoint(pos):
            self.prepare(game)
        elif self.reset.collidepoint(pos) and game.state == "ready":
            self.index = 0
            self.speed = 5.0
        elif self.pause.collidepoint(pos):
            game.pause()
        elif game.state == "ready":
            if self.material.collidepoint(pos):
                self.index = (self.index + 1) % len(self.materials)
            elif self.slider.collidepoint(pos):
                self.dragging = True
                self.set_speed(pos[0])
            elif self.start.collidepoint(pos):
                game.start(self.materials[self.index], self.speed)

    def draw(self, screen, game, font, title):
        box(screen,"#161d34",(912,0,368,720),0)
        box(screen,"#303b59",(912,0,2,720),0)
        ready=game.state=="ready"
        editable = game.state in ("ready", "done")
        accent=PALETTE[self.index%3]
        label(screen,"Пульт запуска",938,28,27)
        label(screen,"Материал панели     /     M",938,88,14,MUTED)
        box(screen,"#212d48",self.material,12)
        box(screen,accent if editable else MUTED,self.material,12,2)
        pygame.draw.circle(screen,accent,(965,149),10)
        label(screen,self.materials[self.index],986,138,17)
        if editable:
            label(screen,"›",1219,146,29,accent,True)
        label(screen,"Скорость    /    ←  →",938,214,14,MUTED)
        label(screen,f"{self.speed:.1f} м/с",1160,208,19,GOLD)
        bar=self.slider
        x=bar.left+round(bar.width*self.speed/MAX_SPEED)
        pygame.draw.line(screen,"#435173",bar.midleft,bar.midright,7)
        pygame.draw.line(screen,GOLD,bar.midleft,(x,bar.centery),7)
        pygame.draw.circle(screen,GOLD if editable else MUTED,(x,bar.centery),11)
        pygame.draw.circle(screen,INK,(x,bar.centery),4)
        label(screen,"0",942,285,13,MUTED)
        label(screen,str(int(MAX_SPEED)),1219,285,13,MUTED)

        def button(rect,text,enabled,primary=False):
            hover=rect.collidepoint(pygame.mouse.get_pos())
            color=(MINT if primary else "#34476b") if enabled else "#222d46"
            box(screen,color,rect,10)
            if hover and enabled:
                box(screen,WHITE,rect,10,2)
            fg=(INK if primary else WHITE) if enabled else MUTED
            label(screen,text,*rect.center,17,fg,True)

        button(self.start,"Запуск   /   Пробел" if game.factory else "Запуск недоступен",
               ready and game.factory is not None and self.speed>0,True)
        button(self.pause,"Продолжить" if game.state=="paused" else "Пауза",
               game.state in ("running","paused"))
        button(self.restart, "Новый опыт  R", not ready, game.state == "done")
        hint = "Скорость и материал сохранятся" if not ready else ("Выбери скорость выше нуля" if not self.speed else "Esc   выход")
        label(screen, hint, 1090, 436, 14, MUTED, True, False)
        box(screen,INK,(938,452,304,193),14)
        label(screen,"ЦЕЛЬ  /  ОСТАТОЧНЫЙ ПРОГИБ",957,469,14,MINT)
        goal="Диапазон пока не задан" if game.target is None else (
            f"{1000*game.target[0]:.2f} – {1000*game.target[1]:.2f} мм")
        label(screen,goal,957,495,18)
        f=game.frame
        for i,(name,value) in enumerate((
            ("Время",f"{f['t']:.2f} с"),
            ("Прогиб",f"{1000*f['D']:.2f} мм"),
            ("Остаток","—" if game.residual is None else f"{1000*game.residual:.2f} мм"))):
            label(screen,name,957,536+32*i,16,MUTED)
            label(screen,value,1116,536+32*i,16)
        if ready:
            button(self.reset, "Настройки по умолчанию", True)
        elif game.state == "done":
            label(screen, "Можно сразу изменить скорость", 1090, 680, 16, MINT, True)
        else:
            label(screen, "Esc   выход", 1090, 680, 15, MUTED, True)
