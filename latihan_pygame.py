import pygame

# inisialisasi
pygame.init()

# mengatur ukuran layar
width = 600
height = 600

screen = pygame.display.set_mode((width, height))
clock = pygame.time.Clock()

# mengganti title
pygame.display.set_caption("Project UAS Pengantar Informatika")

# memuat icon
icon = pygame.image.load("logo.jpg")
pygame.display.set_icon(icon)

# memuat & resize gambar
gambar = pygame.image.load("catlogo.png")
resized = pygame.transform.smoothscale(gambar, (200, 200))


def cat(x, y):
    screen.blit(resized, (x, y))


x = 0
y = 0

x_point = 0
y_point = 0

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT or event.key == ord("a"):
                x_point = -5
            elif event.key == pygame.K_RIGHT or event.key == ord("d"):
                x_point = 5
            elif event.key == pygame.K_UP or event.key == ord("w"):
                y_point = -5
            elif event.key == pygame.K_DOWN or event.key == ord("s"):
                y_point = 5

        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_LEFT, ord("a"), pygame.K_RIGHT, ord("d")):
                x_point = 0
            if event.key in (pygame.K_UP, ord("w"), pygame.K_DOWN, ord("s")):
                y_point = 0

    x += x_point
    y += y_point

    # mengubah warna screen & gambar kucing
    screen.fill("blue")
    cat(x, y)

    pygame.display.update()
    clock.tick(60)

pygame.quit()
