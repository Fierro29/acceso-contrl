
#PUUEBA 1: Brazo robot con control de mando DJI (cinemática directa)
import pygame
import math

pygame.init()
pygame.joystick.init()

WIDTH, HEIGHT = 900, 650
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Brazo Robot - Control DJI")

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 18)

# Inicializar mando
joystick = None
if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()

# Longitudes del robot
L1, L2, L3 = 150, 120, 60

# Ángulos (radianes)
theta1 = -0.5
theta2 = 0.8
theta3 = 0.0

grip_open = True

# ---------------------------
# CINEMÁTICA DIRECTA
# ---------------------------
def forward_kinematics():
    x0, y0 = WIDTH//2, HEIGHT//2 + 80

    x1 = x0 + L1 * math.cos(theta1)
    y1 = y0 - L1 * math.sin(theta1)

    x2 = x1 + L2 * math.cos(theta1 + theta2)
    y2 = y1 - L2 * math.sin(theta1 + theta2)

    x3 = x2 + L3 * math.cos(theta1 + theta2 + theta3)
    y3 = y2 - L3 * math.sin(theta1 + theta2 + theta3)

    return (x0,y0), (x1,y1), (x2,y2), (x3,y3)

# ---------------------------
# DIBUJO
# ---------------------------
def draw():
    screen.fill((18, 22, 28))

    p0, p1, p2, p3 = forward_kinematics()

    # 🧱 BASE (cubo)
    base_size = 60
    base_rect = pygame.Rect(p0[0]-base_size//2, p0[1], base_size, base_size)
    pygame.draw.rect(screen, (70, 70, 80), base_rect)
    pygame.draw.rect(screen, (120, 120, 140), base_rect, 2)

    # Brazo
    pygame.draw.line(screen, (100,200,255), p0, p1, 8)
    pygame.draw.line(screen, (80,170,230), p1, p2, 6)
    pygame.draw.line(screen, (60,140,200), p2, p3, 4)

    # Articulaciones
    for p in [p0, p1, p2]:
        pygame.draw.circle(screen, (220,220,220), (int(p[0]), int(p[1])), 6)

    # Pinza
    spread = 15 if grip_open else 5
    pygame.draw.line(screen, (255,100,100), p3,
                     (p3[0]+spread, p3[1]-10), 3)
    pygame.draw.line(screen, (255,100,100), p3,
                     (p3[0]-spread, p3[1]-10), 3)

    # Texto
    txt1 = font.render(f"θ1: {round(math.degrees(theta1),1)}°", True, (200,200,200))
    txt2 = font.render(f"θ2: {round(math.degrees(theta2),1)}°", True, (200,200,200))
    txt3 = font.render(f"θ3: {round(math.degrees(theta3),1)}°", True, (200,200,200))

    screen.blit(txt1, (20,20))
    screen.blit(txt2, (20,50))
    screen.blit(txt3, (20,80))

    if joystick:
        screen.blit(font.render("Mando DJI conectado", True, (0,255,100)), (20,120))
    else:
        screen.blit(font.render("SIN MANDO", True, (255,80,80)), (20,120))

# ---------------------------
# CONTROL DEL MANDO DJI
# ---------------------------
def apply_controller():
    global theta1, theta2, theta3

    if not joystick:
        return

    pygame.event.pump()

    # ⚠️ Estos ejes pueden variar → ajústalos si hace falta
    axis_left_x = joystick.get_axis(0)
    axis_left_y = joystick.get_axis(1)
    axis_right_y = joystick.get_axis(3)

    deadzone = 0.1

    # Hombro
    if abs(axis_left_y) > deadzone:
        theta1 -= axis_left_y * 0.03

    # Codo
    if abs(axis_right_y) > deadzone:
        theta2 -= axis_right_y * 0.03

    # Muñeca
    if abs(axis_left_x) > deadzone:
        theta3 += axis_left_x * 0.03

# ---------------------------
# LOOP PRINCIPAL
# ---------------------------
running = True
while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Botón para pinza (si el mando lo soporta)
        if event.type == pygame.JOYBUTTONDOWN:
            if event.button == 0:
                grip_open = not grip_open

    apply_controller()
    draw()
    pygame.display.flip()

pygame.quit()





















'''# PUUEBA 2: Brazo robot con control de mando DJI (modo tipo UR)
import pygame
import math

pygame.init()
pygame.joystick.init()

WIDTH, HEIGHT = 900, 650
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Brazo Robot - Control DJI (Modo UR)")

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 18)

# Inicializar mando
joystick = None
if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()

# Longitudes del robot
L1, L2, L3 = 150, 120, 60

# Ángulos (radianes)
theta1 = -0.5
theta2 = 0.8
theta3 = 0.0

# Velocidades articulares
v1, v2, v3 = 0, 0, 0

# Parámetros tipo robot real
MAX_SPEED = 1.5      # rad/s
ACCEL = 3.0          # aceleración
DECEL = 4.0          # frenado
DT = 1/60            # tiempo por frame

# Límites articulares (tipo UR simplificado)
LIMITS = {
    "theta1": (-math.pi, math.pi),
    "theta2": (0, math.radians(135)),
    "theta3": (-math.pi/2, math.pi/2)
}

# Pinza
grip_open = True

# ---------------------------
# CINEMÁTICA DIRECTA
# ---------------------------
def forward_kinematics():
    x0, y0 = WIDTH//2, HEIGHT//2 + 80

    x1 = x0 + L1 * math.cos(theta1)
    y1 = y0 - L1 * math.sin(theta1)

    x2 = x1 + L2 * math.cos(theta1 + theta2)
    y2 = y1 - L2 * math.sin(theta1 + theta2)

    x3 = x2 + L3 * math.cos(theta1 + theta2 + theta3)
    y3 = y2 - L3 * math.sin(theta1 + theta2 + theta3)

    return (x0,y0), (x1,y1), (x2,y2), (x3,y3)

# ---------------------------
# DIBUJO
# ---------------------------
def draw():
    screen.fill((18, 22, 28))

    p0, p1, p2, p3 = forward_kinematics()

    # Base
    base_size = 60
    base_rect = pygame.Rect(p0[0]-base_size//2, p0[1], base_size, base_size)
    pygame.draw.rect(screen, (70, 70, 80), base_rect)
    pygame.draw.rect(screen, (120, 120, 140), base_rect, 2)

    # Brazos
    pygame.draw.line(screen, (100,200,255), p0, p1, 8)
    pygame.draw.line(screen, (80,170,230), p1, p2, 6)
    pygame.draw.line(screen, (60,140,200), p2, p3, 4)

    # Articulaciones
    for p in [p0, p1, p2]:
        pygame.draw.circle(screen, (220,220,220), (int(p[0]), int(p[1])), 6)

    # Pinza
    spread = 15 if grip_open else 5
    pygame.draw.line(screen, (255,100,100), p3, (p3[0]+spread, p3[1]-10), 3)
    pygame.draw.line(screen, (255,100,100), p3, (p3[0]-spread, p3[1]-10), 3)

    # Texto
    txt1 = font.render(f"θ1: {round(math.degrees(theta1),1)}°", True, (200,200,200))
    txt2 = font.render(f"θ2: {round(math.degrees(theta2),1)}°", True, (200,200,200))
    txt3 = font.render(f"θ3: {round(math.degrees(theta3),1)}°", True, (200,200,200))

    screen.blit(txt1, (20,20))
    screen.blit(txt2, (20,50))
    screen.blit(txt3, (20,80))

    if joystick:
        screen.blit(font.render("Mando DJI conectado", True, (0,255,100)), (20,120))
    else:
        screen.blit(font.render("SIN MANDO", True, (255,80,80)), (20,120))

# ---------------------------
# CONTROL TIPO UR
# ---------------------------
def apply_controller():
    global theta1, theta2, theta3
    global v1, v2, v3

    if not joystick:
        return

    pygame.event.pump()

    axis_left_x = joystick.get_axis(0)
    axis_left_y = joystick.get_axis(1)
    axis_right_y = joystick.get_axis(3)

    deadzone = 0.1

    # Velocidad objetivo
    target_v1 = -axis_left_y * MAX_SPEED if abs(axis_left_y) > deadzone else 0
    target_v2 = -axis_right_y * MAX_SPEED if abs(axis_right_y) > deadzone else 0
    target_v3 = axis_left_x * MAX_SPEED if abs(axis_left_x) > deadzone else 0

    # Aceleración progresiva
    def update_velocity(v, target):
        if v < target:
            v += ACCEL * DT
            if v > target:
                v = target
        elif v > target:
            v -= DECEL * DT
            if v < target:
                v = target
        return v

    v1 = update_velocity(v1, target_v1)
    v2 = update_velocity(v2, target_v2)
    v3 = update_velocity(v3, target_v3)

    # Actualizar ángulos
    theta1 += v1 * DT
    theta2 += v2 * DT
    theta3 += v3 * DT

    # Límites articulares
    theta1 = max(LIMITS["theta1"][0], min(theta1, LIMITS["theta1"][1]))
    theta2 = max(LIMITS["theta2"][0], min(theta2, LIMITS["theta2"][1]))
    theta3 = max(LIMITS["theta3"][0], min(theta3, LIMITS["theta3"][1]))

    # Parar si toca límite
    if theta1 == LIMITS["theta1"][0] or theta1 == LIMITS["theta1"][1]:
        v1 = 0
    if theta2 == LIMITS["theta2"][0] or theta2 == LIMITS["theta2"][1]:
        v2 = 0
    if theta3 == LIMITS["theta3"][0] or theta3 == LIMITS["theta3"][1]:
        v3 = 0

# ---------------------------
# LOOP PRINCIPAL
# ---------------------------
running = True
while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.JOYBUTTONDOWN:
            if event.button == 0:
                grip_open = not grip_open

    apply_controller()
    draw()
    pygame.display.flip()

pygame.quit()'''