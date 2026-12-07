import array
import os
import random
import sys
import pygame


def resource_path(relative_path):
    """Mengambil path aset yang kompatibel untuk script biasa maupun hasil build PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def data_path(filename):
    """Path file data yang bisa ditulis (di samping script atau .exe, bukan folder temp PyInstaller)."""
    if getattr(sys, "frozen", False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, filename)


highscore_file = data_path("highscore.txt")


def load_high_score():
    """Membaca skor tertinggi dari file; kalau belum ada atau rusak, mulai dari 0."""
    try:
        with open(highscore_file, "r") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def save_high_score(score):
    """Menyimpan skor tertinggi ke file."""
    try:
        with open(highscore_file, "w") as f:
            f.write(str(score))
    except OSError:
        pass  # kalau gagal menyimpan, game tetap jalan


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
icon = pygame.image.load(resource_path(os.path.join("assets", "logo.jpeg")))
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


# ---------- TAMBAHAN: AWAN ----------
# setiap awan = dictionary berisi posisi (x, y), ukuran, dan kecepatan geser
clouds = [
    {
        "x": random.randint(0, width),
        "y": random.randint(90, 200),
        "size": random.randint(18, 30),
        "speed": random.uniform(0.3, 0.8),
    }
    for _ in range(4)
]


def draw_clouds():
    """Menggambar awan: 3 lingkaran + 1 kotak sebagai dasar rata."""
    for c in clouds:
        cx, cy, s = int(c["x"]), c["y"], c["size"]
        color = (235, 240, 255)
        pygame.draw.circle(screen, color, (cx, cy), s)
        pygame.draw.circle(screen, color, (cx - s, cy + s // 3), s * 2 // 3)
        pygame.draw.circle(screen, color, (cx + s, cy + s // 3), s * 2 // 3)
        pygame.draw.rect(screen, color, (cx - s, cy + s // 3, s * 2, s * 2 // 3))


def update_clouds():
    """Menggeser awan pelan ke kiri; kalau keluar layar, muncul lagi dari kanan."""
    for c in clouds:
        c["x"] -= c["speed"]
        if c["x"] < -60:
            c["x"] = width + 60
            c["y"] = random.randint(90, 200)


# ---------- TAMBAHAN: PANEL SCRAPBOOK ----------
def draw_text_on(surface, text, font, color, pos, anchor="center"):
    """Menulis teks di 'surface' tertentu. anchor = titik pegangan teks (center/midleft/midright)."""
    surf = font.render(text, True, color)
    surface.blit(surf, surf.get_rect(**{anchor: pos}))


def draw_scrapbook(state, best):
    """Menggambar kartu kertas miring berisi statistik game over."""
    ink = (90, 60, 30)  # warna tinta coklat

    # 1) buat kertas kosong (surface terpisah) ukuran 400x340
    panel = pygame.Surface((400, 320), pygame.SRCALPHA)
    panel.fill((255, 248, 220))  # warna krem
    pygame.draw.rect(panel, (120, 90, 50), panel.get_rect(), 4)  # bingkai coklat

    # 2) selotip kuning di tengah atas
    pygame.draw.rect(panel, (255, 220, 100, 210), (150, 0, 100, 28))

    # 3) judul dan stempel
    draw_text_on(panel, "GAME OVER", title_font, "red", (200, 60))
    if state["new_record"]:
        draw_text_on(panel, "REKOR BARU!", button_font, (200, 120, 0), (200, 105))
    else:
        draw_text_on(panel, "Ayo coba lagi!", info_font, ink, (200, 105))

    # 4) baris statistik: nama di kiri, nilai di kanan, garis di bawahnya
    rows = [
        ("Skor Akhir", str(state["score"])),
        ("Skor Tertinggi", str(best)),
        ("Waktu Bertahan", f"{int(state['elapsed_ms'] // 1000)} detik"),
        ("Level Tercapai", str(get_level(state))),
    ]
    for i, (label, value) in enumerate(rows):
        y = 150 + i * 42
        draw_text_on(panel, label, info_font, ink, (40, y), "midleft")
        draw_text_on(panel, value, info_font, ink, (360, y), "midright")
        pygame.draw.line(panel, (200, 180, 140), (40, y + 20), (360, y + 20), 1)

    # 5) miringkan kertas 2 derajat (rotozoom = putar + haluskan) lalu tempel ke layar
    tilted = pygame.transform.rotozoom(panel, -2, 1)
    screen.blit(tilted, tilted.get_rect(center=(width // 2, 265)))


# ---------- TAMBAHAN: LANGIT BERUBAH, MATAHARI/BULAN, BAYANGAN ----------
# warna langit per level: cerah -> sore -> ungu -> malam
sky_colors = [
    (60, 140, 230),
    (230, 120, 60),
    (110, 60, 150),
    (15, 15, 70),
]


def draw_sky(state):
    """Mewarnai langit sesuai level, lalu menggambar matahari (level 1-2) atau bulan (level 3-4)."""
    index = min(get_level(state) - 1, len(sky_colors) - 1)
    screen.fill(sky_colors[index])
    if index < 2:
        pygame.draw.circle(screen, (255, 220, 80), (510, 110), 28)  # matahari
    else:
        pygame.draw.circle(screen, (240, 240, 220), (510, 110), 24)  # bulan


def draw_shadow(state):
    """Bayangan di tanah: makin tinggi kucing melompat, makin kecil bayangannya."""
    lift = (ground_y - cat_height) - state["y"]  # tinggi kucing dari tanah
    factor = max(0.4, 1 - lift / 300)
    shadow_w = int(cat_width * factor)
    center_x = int(state["x"]) + cat_width // 2
    pygame.draw.ellipse(screen, (20, 100, 20), (center_x - shadow_w // 2, ground_y - 4, shadow_w, 12))


def get_level(state):
    """Level kecepatan saat ini (mulai dari 1)."""
    return int((state["obstacle_speed"] - base_speed) / speed_step) + 1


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
        "new_record": False,
    }


high_score = load_high_score()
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

        # geser awan (tambahan)
        update_clouds()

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
                # cek & simpan skor tertinggi
                if state["score"] > high_score:
                    high_score = state["score"]
                    state["new_record"] = True
                    save_high_score(high_score)
                break
            if not obs["scored"] and obs["x"] < state["x"]:
                obs["scored"] = True
                state["score"] += 1

        # hapus rintangan yang sudah keluar layar kiri
        state["obstacles"] = [obs for obs in state["obstacles"] if obs["x"] > -20]

    # render latar, ground, rintangan, dan catlogo
    draw_sky(state)  # langit + matahari/bulan (tambahan)
    if game_state != "menu":
        draw_clouds()  # awan (tambahan), tidak tampil di menu agar teks putih tetap jelas
    draw_ground()
    draw_shadow(state)  # bayangan kucing (tambahan)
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
        draw_centered_text(f"Skor Tertinggi: {high_score}", button_font, "gold", 400)

    elif game_state == "playing":
        score_surf = info_font.render(f"Skor: {state['score']}", True, "white")
        screen.blit(score_surf, (16, 16))
        level_surf = info_font.render(f"Level: {get_level(state)}", True, "white")
        screen.blit(level_surf, (16, 44))
        best_surf = info_font.render(f"Rekor: {max(high_score, state['score'])}", True, "gold")
        screen.blit(best_surf, best_surf.get_rect(topright=(width - 16, 16)))

    elif game_state == "game_over":
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))
        draw_scrapbook(state, high_score)  # kartu scrapbook (tambahan)
        draw_centered_text("SPACE / ENTER : Main Lagi", info_font, "lightyellow", 525)
        draw_centered_text("ESC : Keluar", info_font, "white", 555)

    pygame.display.update()
    dt = clock.tick(60)

pygame.quit()
