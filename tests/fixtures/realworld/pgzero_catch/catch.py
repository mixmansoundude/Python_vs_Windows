WIDTH = 400
HEIGHT = 300

basket = Actor("basket")
basket.pos = 200, 270
apple = Actor("apple")
apple.pos = 120, 0
score = 0


def draw():
    screen.fill((180, 220, 250))
    basket.draw()
    apple.draw()
    screen.draw.text("Score: " + str(score), (10, 10), color="black")


def update():
    global score
    if keyboard.left:
        basket.x -= 5
    if keyboard.right:
        basket.x += 5
    apple.y += 3
    if apple.colliderect(basket):
        score += 1
        apple.pos = 280, 0
    if apple.y > HEIGHT:
        apple.y = 0
