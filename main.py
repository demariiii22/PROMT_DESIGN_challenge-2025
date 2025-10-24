import pygame
import math
import random
from dataclasses import dataclass
from typing import List, Tuple

pygame.init()

WIDTH, HEIGHT = 1400, 900
FPS = 60

# Кольори
UKRAINE_BLUE = (0, 87, 183)
UKRAINE_YELLOW = (255, 215, 0)
NIGHT_SKY = (10, 14, 39)
DAY_SKY = (135, 206, 235)
WATER_DARK = (26, 58, 90)
WATER_LIGHT = (42, 74, 106)
NEON_CYAN = (0, 255, 255)
NEON_GREEN = (0, 255, 128)
NEON_MAGENTA = (255, 0, 255)
PLATFORM_COLOR = (42, 58, 74)


@dataclass
class Particle:
    """Частинка для енергетичних ефектів"""
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    lifetime: int
    max_lifetime: int


@dataclass
class Drone:
    """Дрон з анімацією"""
    angle: float
    radius: float
    center_x: float
    center_y: float
    speed: float
    color: Tuple[int, int, int]
    trail: List[Tuple[int, int]]


class FutureCity:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Місто Майбутнього 2150 - Україна 🇺🇦")
        self.clock = pygame.time.Clock()
        self.running = True

        # Час доби (0-1, де 0 = північ, 0.5 = полудень)
        self.time_of_day = 0.0
        self.time_speed = 0.0005

        # Зірки
        self.stars = [
            (random.randint(0, WIDTH), random.randint(0, HEIGHT // 2),
             random.randint(1, 3), random.random()) for _ in range(200)]

        # Дрони
        self.drones = [
            Drone(0, 180, 300, 250, 0.02, NEON_CYAN, []),
            Drone(90, 200, 700, 300, 0.015, NEON_GREEN, []),
            Drone(180, 150, 1100, 280, 0.025, NEON_MAGENTA, []),
            Drone(45, 220, 500, 200, 0.018, (255, 255, 0), []),
            Drone(270, 190, 950, 250, 0.022, (255, 100, 255), []),
        ]

        # Частинки для енергостанцій
        self.particles = []

        # Анімація хвиль
        self.wave_offset = 0

        # Анімація капсул в трубах
        self.capsule_positions = [0, 0.5]

        # Пульсація енергостанцій
        self.energy_pulse = 0

        # Мерехтіння вікон
        self.window_flicker = {}


    def interpolate_color(self, color1, color2, t):
        """Інтерполяція між двома кольорами"""
        return tuple(int(c1 + (c2 - c1) * t) for c1, c2 in zip(color1, color2))

    def get_sky_color(self):
        """Отримати колір неба в залежності від часу доби"""
        if self.time_of_day < 0.25:
            t = self.time_of_day / 0.25
            return self.interpolate_color(NIGHT_SKY, (30, 40, 80), t)
        elif self.time_of_day < 0.5:
            t = (self.time_of_day - 0.25) / 0.25
            return self.interpolate_color((30, 40, 80), DAY_SKY, t)
        elif self.time_of_day < 0.75:
            t = (self.time_of_day - 0.5) / 0.25
            return self.interpolate_color(DAY_SKY, (255, 150, 100), t)
        else:
            t = (self.time_of_day - 0.75) / 0.25
            return self.interpolate_color((255, 150, 100), NIGHT_SKY, t)

    def draw_stars(self):
        """Малювання зірок (видимі тільки вночі)"""
        if self.time_of_day < 0.3 or self.time_of_day > 0.7:
            visibility = 1.0
            if self.time_of_day < 0.3:
                visibility = 1.0 - (self.time_of_day / 0.3) * 0.5
            else:
                visibility = ((self.time_of_day - 0.7) / 0.3) * 0.5 + 0.5

            for x, y, size, twinkle in self.stars:
                alpha = int(255 * visibility * (0.5 + 0.5 * math.sin(
                    twinkle * 10 + pygame.time.get_ticks() / 300)))
                color = (255, 255,
                         min(255, 200 + int(55 * math.sin(twinkle * 5))))
                s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (*color, alpha), (size, size), size)
                self.screen.blit(s, (x - size, y - size))

    def draw_river(self):
        """Малювання річки з анімацією"""
        river_y = HEIGHT - 250

        # Основна поверхня води
        for i in range(5):
            y = river_y + i * 50
            color = self.interpolate_color(WATER_DARK, WATER_LIGHT, i / 5)
            pygame.draw.rect(self.screen, color, (0, y, WIDTH, 50))

        # Хвилі
        for i in range(30):
            x = i * 50 + self.wave_offset
            if x > WIDTH:
                x -= WIDTH
            y = river_y + 10

            points = []
            for j in range(20):
                wave_x = x + j * 3
                wave_y = y + math.sin((j + self.wave_offset) * 0.3) * 5
                points.append((wave_x, wave_y))

            if len(points) > 1:
                pygame.draw.lines(self.screen, (62, 94, 126), False, points, 2)

    def draw_floating_platform(self, x, y, width, height, city_name):
        """Малювання плаваючої платформи"""
        float_offset = math.sin(pygame.time.get_ticks() / 1000 + x) * 5
        y += float_offset

        # Основа платформи
        pygame.draw.ellipse(self.screen, PLATFORM_COLOR,
                            (x - width // 2, y, width, height))

        # Підсвітка знизу
        glow_surf = pygame.Surface((width - 20, height - 10), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (*NEON_CYAN, 100),
                            (0, 0, width - 20, height - 10))
        self.screen.blit(glow_surf, (x - width // 2 + 10, y + 5))

        # Енергетичні промені
        for i in range(3):
            beam_x = x - width // 2 + width * (i + 1) / 4
            beam_surf = pygame.Surface((4, 50), pygame.SRCALPHA)
            pygame.draw.rect(beam_surf, (*NEON_CYAN, 80), (0, 0, 4, 50))
            self.screen.blit(beam_surf, (beam_x, y + height))

        # Назва міста (чіткий текст)
        font = pygame.font.Font(None, 32)
        # Чорний контур
        text_outline = font.render(city_name, True, (0, 0, 0))
        outline_rect = text_outline.get_rect(center=(x, y + height + 40))
        for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
            self.screen.blit(text_outline,
                             (outline_rect.x + dx, outline_rect.y + dy))

        # Основний текст
        text = font.render(city_name, True, UKRAINE_YELLOW)
        text_rect = text.get_rect(center=(x, y + height + 40))
        self.screen.blit(text, text_rect)

        return y

    def draw_building(self, x, y, width, height, color, has_flag=False):
        """Малювання футуристичної будівлі"""
        # Основний корпус
        pygame.draw.rect(self.screen, color, (x, y, width, height))
        pygame.draw.rect(self.screen, (100, 120, 140), (x, y, width, height),
                         2)

        # Вікна з анімацією
        window_size = 8
        for row in range(int(height / 15)):
            for col in range(int(width / 12)):
                wx = x + 5 + col * 12
                wy = y + 5 + row * 15

                window_id = (x, y, row, col)
                if window_id not in self.window_flicker:
                    self.window_flicker[window_id] = random.random() > 0.3

                if self.window_flicker[window_id]:
                    if random.random() < 0.01:
                        self.window_flicker[window_id] = not \
                        self.window_flicker[window_id]

                    window_colors = [NEON_CYAN, (0, 128, 255), NEON_GREEN,
                                     UKRAINE_YELLOW]
                    window_color = random.choice(window_colors)
                    pygame.draw.rect(self.screen, window_color,
                                     (wx, wy, window_size, window_size))

        # Антена з енергетичною кулею
        antenna_x = x + width // 2
        antenna_y = y - 30
        pygame.draw.line(self.screen, (150, 160, 170), (antenna_x, y),
                         (antenna_x, antenna_y), 3)

        pulse = int(15 + 5 * math.sin(pygame.time.get_ticks() / 200))
        glow_surf = pygame.Surface((pulse * 4, pulse * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*NEON_CYAN, 50), (pulse * 2, pulse * 2),
                           pulse * 2)
        self.screen.blit(glow_surf,
                         (antenna_x - pulse * 2, antenna_y - pulse * 2))
        pygame.draw.circle(self.screen, NEON_CYAN, (antenna_x, antenna_y),
                           pulse // 2)

        # Прапор України
        if has_flag:
            flag_width, flag_height = 20, 15
            flag_x = x + width - flag_width - 5
            flag_y = y + 10
            pygame.draw.rect(self.screen, UKRAINE_BLUE,
                             (flag_x, flag_y, flag_width, flag_height // 2))
            pygame.draw.rect(self.screen, UKRAINE_YELLOW,
                             (flag_x, flag_y + flag_height // 2, flag_width,
                              flag_height // 2))

    def draw_drone(self, drone: Drone):
        """Малювання дрона з анімацією"""
        drone.angle += drone.speed
        x = int(drone.center_x + drone.radius * math.cos(drone.angle))
        y = int(drone.center_y + drone.radius * math.sin(drone.angle))

        drone.trail.append((x, y))
        if len(drone.trail) > 30:
            drone.trail.pop(0)

        # Малювання сліду
        for i, (tx, ty) in enumerate(drone.trail):
            alpha = int(255 * (i / len(drone.trail)))
            surf = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*drone.color, alpha), (3, 3), 3)
            self.screen.blit(surf, (tx - 3, ty - 3))

        # Корпус дрона
        pygame.draw.circle(self.screen, (40, 50, 60), (x, y), 8)
        pygame.draw.circle(self.screen, drone.color, (x, y), 6)

        # Пропелери
        for angle in [0, 90, 180, 270]:
            rad = math.radians(angle)
            prop_x = int(x + 15 * math.cos(rad))
            prop_y = int(y + 15 * math.sin(rad))

            pygame.draw.line(self.screen, (80, 90, 100), (x, y),
                             (prop_x, prop_y), 2)

            rotation = (pygame.time.get_ticks() / 50 + angle) % 360
            for r_angle in [rotation, rotation + 180]:
                r_rad = math.radians(r_angle)
                px1 = int(prop_x + 8 * math.cos(r_rad))
                py1 = int(prop_y + 8 * math.sin(r_rad))
                px2 = int(prop_x - 8 * math.cos(r_rad))
                py2 = int(prop_y - 8 * math.sin(r_rad))
                pygame.draw.line(self.screen, NEON_CYAN, (px1, py1),
                                 (px2, py2), 2)

        # Світловий промінь
        beam_surf = pygame.Surface((20, 100), pygame.SRCALPHA)
        for i in range(100):
            alpha = int(100 * (1 - i / 100))
            pygame.draw.line(beam_surf, (*drone.color, alpha), (10, i),
                             (10, i + 1), 20 - int(i / 5))
        self.screen.blit(beam_surf, (x - 10, y))

    def draw_energy_station(self, x, y, radius):
        """Малювання енергостанції з ефектами"""
        pygame.draw.circle(self.screen, (26, 26, 58), (x, y), radius)

        pulse_radius = int(radius * 0.7 + 10 * math.sin(self.energy_pulse))
        pygame.draw.circle(self.screen, NEON_GREEN, (x, y), pulse_radius, 4)

        glow_surf = pygame.Surface((pulse_radius * 3, pulse_radius * 3),
                                   pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*NEON_GREEN, 30),
                           (pulse_radius * 1.5, pulse_radius * 1.5),
                           pulse_radius * 1.5)
        self.screen.blit(glow_surf,
                         (x - pulse_radius * 1.5, y - pulse_radius * 1.5))

        pygame.draw.circle(self.screen, NEON_CYAN, (x, y), int(radius * 0.4))

        # Промені
        for angle in range(0, 360, 45):
            rad = math.radians(angle + pygame.time.get_ticks() / 20)
            end_x = int(x + radius * 1.8 * math.cos(rad))
            end_y = int(y + radius * 1.8 * math.sin(rad))

            for i in range(10):
                t = i / 10
                beam_x = int(x + (end_x - x) * t)
                beam_y = int(y + (end_y - y) * t)
                alpha = int(150 * (1 - t))
                surf = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*NEON_GREEN, alpha), (3, 3), 3)
                self.screen.blit(surf, (beam_x - 3, beam_y - 3))

        # Генерація частинок
        if random.random() < 0.3:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 3)
            self.particles.append(Particle(
                x, y,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                NEON_GREEN,
                0, 60
            ))

    def update_particles(self):
        """Оновлення та малювання частинок"""
        for particle in self.particles[:]:
            particle.x += particle.vx
            particle.y += particle.vy
            particle.lifetime += 1

            if particle.lifetime >= particle.max_lifetime:
                self.particles.remove(particle)
            else:
                alpha = int(
                    255 * (1 - particle.lifetime / particle.max_lifetime))
                surf = pygame.Surface((6, 6), pygame.SRCALPHA)
                pygame.draw.circle(surf, (*particle.color, alpha), (3, 3), 3)
                self.screen.blit(surf,
                                 (int(particle.x) - 3, int(particle.y) - 3))

    def draw_transport_tube(self, x1, y1, x2, y2, color, capsule_pos):
        """Малювання транспортної труби з капсулою"""
        pygame.draw.line(self.screen, (100, 120, 140), (x1, y1), (x2, y2), 10)
        pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 6)

        t = capsule_pos % 1.0
        capsule_x = int(x1 + (x2 - x1) * t)
        capsule_y = int(y1 + (y2 - y1) * t)

        glow_surf = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*UKRAINE_YELLOW, 100), (15, 15), 15)
        self.screen.blit(glow_surf, (capsule_x - 15, capsule_y - 15))

        pygame.draw.circle(self.screen, UKRAINE_YELLOW, (capsule_x, capsule_y),
                           8)
        pygame.draw.circle(self.screen, (255, 255, 255),
                           (capsule_x, capsule_y), 4)

    def draw_hologram_text(self, text, x, y, color, size=36):
        """Малювання голографічного тексту"""
        font = pygame.font.Font(None, size)

        # Спочатку чорний контур для чіткості
        text_outline = font.render(text, True, (0, 0, 0))
        outline_rect = text_outline.get_rect(center=(x, y))
        for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
            self.screen.blit(text_outline,
                             (outline_rect.x + dx, outline_rect.y + dy))

        # Основний текст
        text_surf = font.render(text, True, color)
        text_rect = text_surf.get_rect(center=(x, y))
        self.screen.blit(text_surf, text_rect)

    def run(self):
        """Головний цикл"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False

            # Оновлення анімацій
            self.time_of_day = (self.time_of_day + self.time_speed) % 1.0
            self.wave_offset = (self.wave_offset + 2) % 50
            self.energy_pulse += 0.05

            for i in range(len(self.capsule_positions)):
                self.capsule_positions[i] = (self.capsule_positions[
                                                 i] + 0.005) % 1.0

            # Очистка екрану
            sky_color = self.get_sky_color()
            self.screen.fill(sky_color)

            # Малювання зірок
            self.draw_stars()

            # Малювання річки
            self.draw_river()

            # Платформи міст
            platform_data = [
                (350, HEIGHT - 500, 200, 30, "Львів"),
                (700, HEIGHT - 450, 250, 35, "Київ"),
                (1050, HEIGHT - 480, 180, 28, "Одеса"),
            ]

            platforms = []
            for x, y, w, h, name in platform_data:
                top_y = self.draw_floating_platform(x, y, w, h, name)
                platforms.append({'x': x, 'top_y': top_y, 'width': w})

            # Будівлі на платформах
            buildings = [
                (300, 0, 40, 120, (26, 42, 58), True),
                (350, 0, 35, 90, (26, 42, 58), False),
                (395, 0, 45, 140, (26, 42, 58), True),
                (650, 1, 50, 150, (26, 42, 58), True),
                (710, 1, 45, 130, (26, 42, 58), False),
                (765, 1, 40, 110, (26, 42, 58), True),
                (1020, 2, 38, 100, (26, 42, 58), True),
                (1068, 2, 42, 120, (26, 42, 58), False),
                (1120, 2, 35, 95, (26, 42, 58), True),
            ]

            for bx, platform_idx, bw, bh, bc, flag in buildings:
                by = platforms[platform_idx]['top_y'] - bh
                self.draw_building(bx, by, bw, bh, bc, flag)

            # Транспортні труби
            self.draw_transport_tube(440, platforms[0]['top_y'] - 60, 650,
                                     platforms[1]['top_y'] - 70, NEON_CYAN,
                                     self.capsule_positions[0])
            self.draw_transport_tube(765, platforms[1]['top_y'] - 50, 1020,
                                     platforms[2]['top_y'] - 40, NEON_GREEN,
                                     self.capsule_positions[1])

            # Дрони
            for drone in self.drones:
                self.draw_drone(drone)

            # Енергостанції
            self.draw_energy_station(150, 350, 40)
            self.draw_energy_station(1250, 320, 45)

            # Частинки
            self.update_particles()

            # Голографічні написи
            self.draw_hologram_text("УКРАЇНА 2150", WIDTH // 2, 80, NEON_CYAN,
                                    48)
            self.draw_hologram_text("Технологічне серце Європи", WIDTH // 2,
                                    120, NEON_GREEN, 28)
            self.draw_hologram_text("AI-Powered Smart Cities", WIDTH // 2, 150,
                                    UKRAINE_YELLOW, 24)

            # Інформація
            time_text = "🌙 Ніч" if self.time_of_day < 0.25 or self.time_of_day > 0.75 else "☀️ День"
            font_small = pygame.font.Font(None, 24)
            info_surf = font_small.render(
                f"{time_text} | FPS: {int(self.clock.get_fps())}", True,
                (200, 200, 200))
            self.screen.blit(info_surf, (10, 10))

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("👋 Дякуємо за перегляд! Слава Україні! 🇺🇦")


if __name__ == "__main__":
    city = FutureCity()
    city.run()