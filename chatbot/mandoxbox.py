import pygame

pygame.init()
pygame.joystick.init()

print("Mandos detectados:", pygame.joystick.get_count())

if pygame.joystick.get_count() > 0:
    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print("Nombre:", joystick.get_name())