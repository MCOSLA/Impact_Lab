"""Игровая камера. Декорации не участвуют в расчёте."""
from functools import lru_cache
import math
import pygame as pg

INK = "#0c1121"
WHITE = "#f4f4ff"
MUTED = "#98aacd"
GOLD = "#ffb448"
MINT = "#5ef5db"
PINK = "#ff687e"
PALETTE = (MINT, "#ff947a", "#b8acff")


@lru_cache(None)
def face(size, bold=True):
    return pg.font.SysFont("arial", size, bold=bold)


def label(s, value, x, y, size=16, color=WHITE, center=False, bold=True):
    img = face(size, bold).render(str(value), True, color)
    s.blit(img, img.get_rect(center=(x,y)) if center else (x,y))


def box(s, color, rect, radius=8, width=0):
    pg.draw.rect(s, color, rect, width, border_radius=radius)


def room(s):
    s.fill(INK)
    box(s, "#19243d", (0,135,912,393), 0)
    box(s, "#354465", (0,525,912,5), 0)
    box(s, "#11192e", (0,530,912,24), 0)


def gate(s, opened, progress):
    light = MINT if opened else PINK
    box(s,"#0a0e20",(637,207,234,322),26)
    box(s,"#53628a",(645,215,218,312),21,5)
    box(s,"#122839",(666,247,176,276),9)

    s.set_clip((666,247,176,276))
    for side in (-1,1):
        x = (666 if side<0 else 756) + side*int(progress*86)
        box(s,"#3e4c71",(x,247,86,276),4)
        box(s,"#25304f",(x+9,256,68,256),6)
        box(s,light,(x+(79 if side<0 else 3),293,4,162),2)
    s.set_clip(None)
    box(s,light,(704,225,100,6),3)

    if progress < 0.1:
        pg.draw.circle(s,INK,(754,380),40)
        pg.draw.circle(s,light,(754,380),36,2)
        box(s,light,(742,360,24,28),12,4)
        box(s,light,(736,376,36,23),4)
        pg.draw.circle(s,INK,(754,386),4)
    label(s,"ОТКРЫТО" if opened else "ЗАКРЫТО",754,186,15,light,True)


def row_depths(original, positions):
    """Максимальное смещение вправо по исходным рядам, сверху вниз."""
    rows = {}
    for (x0, y0), (x, _) in zip(original, positions):
        rows[y0] = max(rows.get(y0, 0.0), x - x0)
    return tuple(rows[y] for y in sorted(rows, reverse=True))


@lru_cache(maxsize=8)
def dent_image(depths, tint):
    # Ширина условна. По высоте интерполируем смещения равноотстоящих рядов.
    image = pg.Surface((65, 65))
    base = pg.Color(tint).lerp("#e4ebff", 0.24)
    dark = pg.Color("#10192c")
    weights = [math.exp(-0.5 * ((x - 32) / 10) ** 2) for x in range(65)]
    for y in range(65):
        row = y * (len(depths) - 1) / 64
        i = int(row)
        a, b = depths[i], depths[min(i + 1, len(depths) - 1)]
        depth = a + (b - a) * (row - i)
        for x, weight in enumerate(weights):
            # Одна шкала для всех материалов, без нормировки по пику опыта.
            shade = 1 - math.exp(-depth * weight / 0.055)
            image.set_at((x, y), base.lerp(dark, shade))
    return pg.transform.smoothscale(image, (118, 118))


def draw_front(s, game, tint):
    depths = row_depths(game.original, game.frame["positions"])
    box(s, "#10192c", (28, 149, 332, 140), 12)
    s.blit(dent_image(depths, tint), (39, 160))
    box(s, "#8497b9", (39, 160, 118, 118), 0, 1)
    label(s, "Вид спереди", 173, 161, 19)
    label(s, "Схема вмятины", 173, 187, 15, MUTED, False, False)
    settled = game.residual is not None
    depth = game.residual if settled else game.frame["D"]
    label(s, "Остаток" if settled else "Прогиб", 173, 222, 15, MUTED)
    label(s, f"{1000 * depth:.2f} мм", 173, 244, 22, tint)


def draw_scene(s, game, font, title, ui):
    room(s)
    now = pg.time.get_ticks()
    tint = PALETTE[ui.index % 3]
    label(s,"IMPACT  /  LAB",34,19,19,MINT)
    label(s,"КАМЕРА   01",772,21,15,MUTED)
    label(s,"Шлюз открыт!" if game.door_open else "Открой шлюз",32,47,38)
    goal = ("Подбери материал панели и скорость шара." if game.target is None else
            f"После удара на панели должна остаться вмятина от {game.target[0]*1000:g} до {game.target[1]*1000:g} мм.")
    label(s,goal,
          35,99,19,MUTED,False,False)
    if not game.door_open:
        ui.open_since = None
    elif getattr(ui,"open_since",None) is None:
        ui.open_since = now
    progress = min(1,(now-ui.open_since)/550) if game.door_open else 0
    draw_front(s, game, tint)
    gate(s,game.door_open,progress)
    wire = MINT if game.door_open else GOLD
    route = [(565,248),(604,248),(604,229),(646,229)]
    pg.draw.lines(s,INK,False,route,11)
    pg.draw.lines(s,wire,False,route,3)
    f = game.frame

    def project(p):
        return round(65+122*p[0]), round(550-122*p[1])

    s.set_clip((0,140,910,405))
    pts = [project(p) for p in f["positions"]]
    orig = [project(p) for p in game.original]
    fixed = set(f["fixed"])
    for x in (464,537):
        box(s,INK,(x-13,492,26,34),4)
    for y in (224,494):
        box(s,"#0d162a",(443,y,116,16),5)
        box(s,tint,(454,y+5,94,4),2)
    for i,j in f["edges"]:
        pg.draw.line(s,"#62759b",orig[i],orig[j])
    for i,j in f["edges"]:
        pg.draw.line(s,tint,pts[i],pts[j],2)
    for i,p in enumerate(pts):
        pg.draw.circle(s,INK,p,6)
        pg.draw.circle(s,WHITE if i in fixed else tint,p,4)
    label(s,"ПАНЕЛЬ",500,201,15,tint,True)
    # Магнитная стартовая площадка и индикатор скорости.
    box(s,INK,(110,495,86,32),6)
    box(s,"#4c597a",(121,478,64,26),4)
    box(s,GOLD,(126,480,54,4),2)
    for y in range(411,474,13):
        box(s,"#827057",(139,y,28,2),1)
    ball = project(f["ball"])
    radius = max(1, round(122*f["radius"]))

    pg.draw.circle(s,GOLD,ball,radius)
    if game.state=="ready":
        label(s,f"{ui.speed:.1f} м/с",153,311,19,GOLD,True)
        for i in range(math.ceil(ui.speed)):
            x=194+i*23
            pg.draw.lines(s,GOLD,False,
                          [(x,360),(x+7,367),(x,374)],3)
    s.set_clip(None)
    box(s,"#11192e",(23,565,866,137),15)
    if len(game.history)<2:
        for i,(name,desc) in enumerate((("Панель","Выбери материал"),("Скорость","Настрой скорость"),("Шлюз","Попади в диапазон"))):
            x=47+280*i
            label(s,f"0{i+1}",x,584,23,tint)
            label(s,name,x+44,583,20)
            label(s,desc,x+44,613,17,MUTED,False,False)
    else:
        last=max(game.history[-1][0],1e-9)
        peak=max(game.peak,1e-12)
        label(s,"Прогиб, мм",45,581,16,tint)
        pg.draw.lines(s, "#51617a", False, [(188,568),(188,633),(753,633)], 1)
        if game.target and peak >= game.target[0]:
            top = 633 - round(52 * min(peak,game.target[1]) / peak)
            bottom = 633 - round(52 * game.target[0] / peak)
            box(s,"#205051",(188,top,565,max(1,bottom-top)),0)
        label(s,"0",180,636,12,MUTED)
        label(s,"Время, с",438,634,13,MUTED)
        label(s,f"Пик {game.peak*1000:.2f}",45,610,16)
        coords=[(188+int(565*t/last),633-int(52*d/peak)) for t,d in game.history]
        pg.draw.lines(s,tint,False,coords,2)
        label(s,f"{last:.2f} с",770,608,16,MUTED)
    pg.draw.line(s,"#2b3751",(44,650),(866,650))
    label(s,game.message,45,664,17,MUTED,False,False)
