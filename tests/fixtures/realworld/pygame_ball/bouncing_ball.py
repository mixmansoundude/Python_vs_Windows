import pygame

pygame.init()
screen = pygame.display.set_mode((480, 320))
pygame.display.set_caption("Bouncing ball")
clock = pygame.time.Clock()

ball = pygame.image.load("ball.png").convert_alpha()
box = ball.get_rect(topleft=(40, 60))
speed = [4, 3]

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    box.move_ip(speed)
    if box.left < 0 or box.right > 480:
        speed[0] = -speed[0]
    if box.top < 0 or box.bottom > 320:
        speed[1] = -speed[1]

    screen.fill((20, 40, 80))
    screen.blit(ball, box)
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
