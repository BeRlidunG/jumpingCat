import array
import os
import random
import sys
import pygame


def resource_path(relative_path):
    """Mengambil path aset yang kompatibel untuk script biasa maupun hasil build PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

# inisialisasi
pygame.init()

# mengatur ukuran layar & ground
width = 600
height = 600
ground_y = 500

screen = pygame.display.set_mode((width, height))
clock = pygame.time.Clock()

# mengganti title & icon
pygame.display.set_caption("Project UAS Pengantar Informatika")
icon = pygame.image.load(resource_path(os.path.join("assets", "logo.jpg")))
pygame.display.set_icon(icon)

# font untuk menu, skor, dan game over
title_font = pygame.font.SysFont(None, 56)
info_font = pygame.font.SysFont(None, 28)
button_font = pygame.font.SysFont(None, 36)

# memuat gambar, potong area transparan, lalu resize proporsional
raw_cat = pygame.image.load(resource_path(os.path.join("assets", "catlogo.png"))).convert_alpha()
cat_bbox = raw_cat.get_bounding_rect()
cropped_cat = raw_cat.subsurface(cat_bbox)
cat_width = 100
cat_height = int(cat_width * cat_bbox.height / cat_bbox.width)
resized_cat = pygame.transform.smoothscale(cropped_cat, (cat_width, cat_height))

# parameter fisika & rintangan
gravity = 0.7
jump_power = -15
line_thickness = 8
base_speed = 6.0
speed_step = 1.5
max_speed = 11.0
speed_interval_ms = 30000

# memuat musik latar & sound effect
if not pygame.mixer.get_init():
    pygame.mixer.init()
pygame.mixer.music.load(resource_path(os.path.join("assets", "backsound.flac")))
pygame.mixer.music.set_volume(0.5)
pygame.mixer.music.play(-1)

speedup_sound = pygame.mixer.Sound(resource_path(os.path.join("assets", "chacing.mp3")))
speedup_sound.set_volume(0.8)

def trim_leading_silence(sound, threshold=200):
    """Memotong bagian hening di awal sound agar langsung berbunyi saat diputar."""
    mixer_cfg = pygame.mixer.get_init()
    if not mixer_cfg or abs(mixer_cfg[1]) != 16:
        return sound
    channels = mixer_cfg[2]
    raw = sound.get_raw()
    samples = array.array("h", raw)
    for i in range(0, len(samples), channels):
        if any(abs(samples[i + ch]) > threshold for ch in range(channels)):
            byte_offset = (i // channels) * channels * 2
            return pygame.mixer.Sound(buffer=raw[byte_offset:])
    return sound


jump_sound = trim_leading_silence(
    pygame.mixer.Sound(resource_path(os.path.join("assets", "fart.mp3")))
)
jump_sound.set_volume(0.8)

start_button = pygame.Rect(width // 2 - 90, 260, 180, 52)


def draw_ground():
    """Menggambar lantai/ground tempat catlogo berjalan."""
    pygame.draw.rect(screen, "forestgreen", (0, ground_y, width, height - ground_y))
    pygame.draw.line(screen, "darkgreen", (0, ground_y), (width, ground_y), 4)


def draw_cat(px, py):
    """Menggambar sprite catlogo pada posisi (px, py)."""
    screen.blit(resized_cat, (px, py))


def draw_obstacles(obstacles):
    """Menggambar semua rintangan garis di atas ground."""
    for obs in obstacles:
        obs_x = int(obs["x"])
        pygame.draw.line(
            screen,
            "yellow",
            (obs_x, ground_y),
            (obs_x, ground_y - obs["height"]),
            line_thickness,
        )


def draw_centered_text(text, font, color, center_y):
    """Menampilkan teks rata tengah pada posisi vertikal center_y."""
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=(width // 2, center_y))
    screen.blit(surf, rect)


def reset_game():
    """Mengembalikan state permainan ke kondisi awal."""
    return {
        "x": 60,
        "y": ground_y - cat_height,
        "y_vel": 0.0,
        "on_ground": True,
        "obstacles": [],
        "spawn_timer": 0,
        "next_spawn": random.randint(15, 45),
        "elapsed_ms": 0,
        "obstacle_speed": base_speed,
        "score": 0,
    }


state = reset_game()
game_state = "menu"  # "menu", "playing", "game_over"
dt = 0

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if game_state == "menu":
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                state = reset_game()
                game_state = "playing"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if start_button.collidepoint(event.pos):
                    state = reset_game()
                    game_state = "playing"

        elif game_state == "playing":
            # K_UP / W hanya untuk lompat saat di ground; K_DOWN / S dinonaktifkan
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_w):
                if state["on_ground"]:
                    state["y_vel"] = jump_power
                    state["on_ground"] = False
                    jump_sound.play()

        elif game_state == "game_over":
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_r):
                    state = reset_game()
                    game_state = "playing"
                elif event.key == pygame.K_ESCAPE:
                    running = False

    if game_state == "playing":
        # naikkan kecepatan rintangan setiap 30 detik hingga batas max_speed
        state["elapsed_ms"] += dt
        speed_level = state["elapsed_ms"] // speed_interval_ms
        new_speed = min(max_speed, base_speed + speed_level * speed_step)
        if new_speed > state["obstacle_speed"]:
            state["obstacle_speed"] = new_speed
            speedup_sound.play()

        # gerak kiri/kanan hanya di sepanjang sumbu X
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            state["x"] -= 5
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            state["x"] += 5

        # batasi gerak horizontal agar tetap di dalam layar
        max_x = width - cat_width
        if state["x"] < 0:
            state["x"] = 0
        elif state["x"] > max_x:
            state["x"] = max_x

        # gravitasi & batasan agar tetap di atas ground
        state["y_vel"] += gravity
        state["y"] += state["y_vel"]
        ground_top = ground_y - cat_height
        if state["y"] >= ground_top:
            state["y"] = ground_top
            state["y_vel"] = 0.0
            state["on_ground"] = True

        # spawn rintangan satu persatu (hanya muncul setelah rintangan sebelumnya keluar layar)
        if not state["obstacles"]:
            state["spawn_timer"] += 1
            if state["spawn_timer"] >= state["next_spawn"]:
                state["obstacles"].append(
                    {
                        "x": width + 20,
                        "height": random.randint(45, 85),
                        "scored": False,
                    }
                )
                state["spawn_timer"] = 0
                state["next_spawn"] = random.randint(15, 55)

        # update posisi rintangan, skor, dan cek tabrakan
        cat_rect = pygame.Rect(state["x"], state["y"], cat_width, cat_height).inflate(-14, -8)
        for obs in state["obstacles"]:
            obs["x"] -= state["obstacle_speed"]
            obs_rect = pygame.Rect(
                obs["x"] - line_thickness // 2,
                ground_y - obs["height"],
                line_thickness,
                obs["height"],
            )
            if cat_rect.colliderect(obs_rect):
                game_state = "game_over"
                break
            if not obs["scored"] and obs["x"] < state["x"]:
                obs["scored"] = True
                state["score"] += 1

        # hapus rintangan yang sudah keluar layar kiri
        state["obstacles"] = [obs for obs in state["obstacles"] if obs["x"] > -20]

    # render latar, ground, rintangan, dan catlogo
    screen.fill("blue")
    draw_ground()
    draw_obstacles(state["obstacles"])
    draw_cat(state["x"], state["y"])

    if game_state == "menu":
        draw_centered_text("CAT RUNNER", title_font, "white", 150)
        draw_centered_text("A/D atau Kiri/Kanan: Jalan  |  W/Atas: Lompat", info_font, "white", 205)
        pygame.draw.rect(screen, "gold", start_button, border_radius=10)
        pygame.draw.rect(screen, "black", start_button, 3, border_radius=10)
        start_text = button_font.render("START", True, "black")
        screen.blit(start_text, start_text.get_rect(center=start_button.center))
        draw_centered_text("Klik START atau tekan SPACE / ENTER", info_font, "lightyellow", 340)

    elif game_state == "playing":
        score_surf = info_font.render(f"Skor: {state['score']}", True, "white")
        screen.blit(score_surf, (16, 16))

    elif game_state == "game_over":
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))
        draw_centered_text("GAME OVER", title_font, "red", 200)
        draw_centered_text(f"Skor Akhir: {state['score']}", button_font, "white", 260)
        draw_centered_text("Tekan SPACE / ENTER untuk Main Lagi", info_font, "lightyellow", 315)
        draw_centered_text("Tekan ESC untuk Keluar", info_font, "white", 350)

    pygame.display.update()
    dt = clock.tick(60)

pygame.quit()
