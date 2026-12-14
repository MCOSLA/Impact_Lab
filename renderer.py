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


def glow(s, xy, radius, color):
    layer = pg.Surface((2*radius, 2*radius), pg.SRCALPHA)
    for r in range(radius, 0, -3):
        pg.draw.circle(layer, (*pg.Color(color)[:3], int(78*(1-r/radius)**2)),
                       (radius, radius), r)
    s.blit(layer, (xy[0]-radius, xy[1]-radius))


@lru_cache(1)
def room():
    s = pg.Surface((912, 720))
    s.fill(INK)
    for y in range(135, 536):
        pg.draw.line(s, pg.Color("#10162b").lerp("#334170", (y-135)/401),
                     (0,y), (911,y))
    for x in range(-40, 912, 160):
        box(s,"#161f38",(x,138,9,400),0)
        box(s,"#455379",(x+9,138,2,400),0)
        for y in (190, 465):
            box(s,"#536185",(x+16,y,6,6),2)
    for x in (100,360,660):
        pg.draw.polygon(s,"#273455",[(x,147),(x+112,147),(x+158,245),(x-46,245)])
        box(s,"#111627",(x-12,134,136,23),4)
        box(s,"#a4d9ff",(x,148,112,5),2)
        glow(s,(x+55,155),90,"#77caff")
    for x in range(-700,1700,82):
        pg.draw.line(s,"#334569",(450+(x-450)//3,536),(x,720))
    for y in (536,548,566,594,638,706):
        pg.draw.line(s,"#394a71",(0,y),(911,y))
    box(s,"#0b1020",(0,525,912,14),0)
    for x in range(0,912,32):
        pg.draw.polygon(s,"#4f5371",[(x,536),(x+13,536),(x+22,527),(x+9,527)])
    return s


def gate(s, opened, progress):
    light = MINT if opened else PINK
    box(s,"#0a0e20",(637,207,234,322),26)
    box(s,"#53628a",(645,215,218,312),21,5)
    box(s,"#122839",(666,247,176,276),9)
    glow(s,(754,376),145,MINT)
    s.set_clip((666,247,176,276))
    for side in (-1,1):
        x = (666 if side<0 else 756) + side*int(progress*86)
        box(s,"#3e4c71",(x,247,86,276),4)
        box(s,"#25304f",(x+9,256,68,256),6)
        for y in (272,462):
            for i in range(4):
                box(s,"#11182f",(x+20,y+8*i,46,4),2)
        box(s,light,(x+(79 if side<0 else 3),293,4,162),2)
    s.set_clip(None)
    box(s,light,(704,225,100,6),3)
    glow(s,(754,228),65,light)
    if progress < 0.1:
        pg.draw.circle(s,INK,(754,380),40)
        pg.draw.circle(s,light,(754,380),36,2)
        box(s,light,(742,360,24,28),12,4)
        box(s,light,(736,376,36,23),4)
        pg.draw.circle(s,INK,(754,386),4)
    label(s,"ОТКРЫТО" if opened else "ЗАКРЫТО",754,186,15,light,True)


def draw_scene(s, game, font, title, ui):
    s.blit(room(),(0,0))
    now = pg.time.get_ticks()
    tint = PALETTE[ui.index % 3]
    label(s,"IMPACT  /  LAB",34,19,19,MINT)
    label(s,"КАМЕРА   01",772,21,15,MUTED)
    label(s,"Открой шлюз",32,47,38)
    label(s,"Подбери материал панели и скорость шара, чтобы открыть дверь.",
          35,99,19,MUTED,False,False)
    if not game.door_open:
        ui.open_since = None
    elif getattr(ui,"open_since",None) is None:
        ui.open_since = now
    progress = min(1,(now-ui.open_since)/550) if game.door_open else 0
    gate(s,game.door_open,progress)
    wire = MINT if game.door_open else GOLD
    route = [(565,248),(604,248),(604,229),(646,229)]
    pg.draw.lines(s,INK,False,route,11)
    pg.draw.lines(s,wire,False,route,3)
    pg.draw.circle(s,WHITE,(607+now//28%37,229),3)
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
    glow(s,ball,70,GOLD)
    pg.draw.circle(s,"#e46030",ball,radius)
    pg.draw.circle(s,GOLD,(ball[0]-1,ball[1]-2),max(1,radius-3))
    pg.draw.circle(s,"#fff0ac",(ball[0]-6,ball[1]-7),max(1,radius//4))
    if game.state=="ready":
        label(s,f"{ui.speed:.1f} м/с",153,311,19,GOLD,True)
        for i in range(math.ceil(ui.speed)):
            x=194+i*23
            pg.draw.lines(s,GOLD if i==now//115%10 else "#c99b69",False,
                          [(x,360),(x+7,367),(x,374)],3)
    s.set_clip(None)
    box(s,"#11192e",(23,565,866,137),15)
    if len(game.history)<2:
        for i,(name,desc) in enumerate((("Панель","Выбери материал"),("Импульс","Настрой скорость"),("Шлюз","Попади в диапазон"))):
            x=47+280*i
            label(s,f"0{i+1}",x,584,23,tint)
            label(s,name,x+44,583,20)
            label(s,desc,x+44,613,17,MUTED,False,False)
    else:
        last=max(game.history[-1][0],1e-9)
        peak=max(game.peak,1e-12)
        label(s,"Прогиб, мм",45,581,16,tint)
        label(s,f"Пик {game.peak*1000:.2f}",45,610,16)
        coords=[(188+int(565*t/last),633-int(52*d/peak)) for t,d in game.history]
        pg.draw.lines(s,tint,False,coords,2)
        label(s,f"{last:.2f} с",770,608,16,MUTED)
    pg.draw.line(s,"#2b3751",(44,650),(866,650))
    label(s,game.message,45,664,17,MUTED,False,False)
