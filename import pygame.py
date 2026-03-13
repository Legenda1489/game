import pygame
import math
import random
import os
import sys

pygame.init()

if pygame.mixer.get_init() is None:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Neon Survivor")
clock = pygame.time.Clock()
FPS = 60

current_fullscreen = False
music_volume = 0.5

music_loaded = False
music_files = ["music.mp3", "music.wav", "music.ogg", "background.mp3", "bgm.mp3"]

for music_file in music_files:
    if os.path.exists(music_file):
        try:
            pygame.mixer.music.load(music_file)
            pygame.mixer.music.set_volume(music_volume)
            pygame.mixer.music.play(-1)
            music_loaded = True
            break
        except Exception as e:
            pass

BLACK = (5, 5, 15)
WHITE = (255, 255, 255)
NEON_BLUE = (0, 255, 255)
NEON_RED = (255, 50, 50)
NEON_ORANGE = (255, 150, 0)
NEON_PURPLE = (200, 50, 255)
NEON_GREEN = (50, 255, 50)
NEON_PINK = (255, 50, 200)
NEON_GOLD = (255, 215, 0)
NEON_CYAN = (0, 200, 255)
NEON_YELLOW = (255, 255, 0)
DARK_PANEL = (15, 15, 35)
GRAY = (80, 80, 90)

PLAYER_COLORS = [
    ("Blue", NEON_BLUE),
    ("Green", NEON_GREEN),
    ("Red", NEON_RED),
    ("Purple", NEON_PURPLE),
    ("Orange", NEON_ORANGE),
    ("Cyan", NEON_CYAN),
    ("Yellow", NEON_YELLOW),
    ("Pink", NEON_PINK),
]

ENEMY_TYPES = {
    'scout': {'color': NEON_ORANGE, 'speed': 4.0, 'hp_mult': 0.5, 'size': 25, 'coins': 3},
    'normal': {'color': NEON_RED, 'speed': 2.5, 'hp_mult': 1.0, 'size': 30, 'coins': 5},
    'tank': {'color': NEON_PURPLE, 'speed': 1.5, 'hp_mult': 2.5, 'size': 40, 'coins': 10},
    'rusher': {'color': NEON_GREEN, 'speed': 3.5, 'hp_mult': 0.8, 'size': 28, 'coins': 4},
}

class Background:
    def __init__(self):
        self.offset_y = 0
        self.grid_size = 60
        self.speed = 1.0
        self.pulse = 0
        
    def update(self):
        self.offset_y = (self.offset_y + self.speed) % self.grid_size
        self.pulse += 0.02
        
    def draw(self, surface):
        for y in range(0, HEIGHT, 4):
            ratio = y / HEIGHT
            color = (
                int(5 + 20 * ratio),
                int(5 + 10 * ratio),
                int(15 + 40 * ratio)
            )
            pygame.draw.line(surface, color, (0, y), (WIDTH, y), 4)
        
        for y in range(int(self.offset_y), HEIGHT, self.grid_size):
            brightness = int(60 + 30 * math.sin(self.pulse + y * 0.01))
            color = (brightness//2, brightness//2, min(255, brightness))
            pygame.draw.line(surface, color, (0, y), (WIDTH, y), 1)
        
        for x in range(0, WIDTH, self.grid_size):
            brightness = int(60 + 30 * math.sin(self.pulse + x * 0.01))
            color = (brightness//2, brightness//2, min(255, brightness))
            pygame.draw.line(surface, color, (x, 0), (x, HEIGHT), 1)

class Particle(pygame.sprite.Sprite):
    def __init__(self, x, y, color):
        super().__init__()
        size = random.randint(3, 7)
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size//2, size//2), size//2)
        self.rect = self.image.get_rect(center=(x, y))
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 6)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = 40
        self.alpha = 255

    def update(self):
        self.rect.x += self.vx
        self.rect.y += self.vy
        self.life -= 1
        self.alpha = max(0, self.life * 6)
        self.image.set_alpha(self.alpha)
        if self.life <= 0:
            self.kill()

class FireEffect(pygame.sprite.Sprite):
    def __init__(self, enemy):
        super().__init__()
        self.enemy = enemy
        self.life = 180
        self.damage_timer = 0
        self.damage_interval = 30
        self.damage = 5
        self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
        self.rect = self.image.get_rect()
        
    def update(self):
        self.life -= 1
        self.damage_timer += 1
        
        if self.damage_timer >= self.damage_interval:
            self.damage_timer = 0
            if self.enemy and self.enemy.alive():
                self.enemy.hp -= self.damage
                for _ in range(2):
                    p = Particle(
                        self.enemy.rect.centerx + random.randint(-10, 10),
                        self.enemy.rect.centery + random.randint(-10, 10),
                        NEON_ORANGE
                    )
                    particles.add(p)
        
        if self.life <= 0 or (self.enemy and not self.enemy.alive()):
            self.kill()

class Coin(pygame.sprite.Sprite):
    def __init__(self, x, y, value=1):
        super().__init__()
        self.value = value
        self.image = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.circle(self.image, NEON_GOLD, (10, 10), 10)
        pygame.draw.circle(self.image, WHITE, (10, 10), 8, 2)
        self.rect = self.image.get_rect(center=(x, y))
        self.life = 800

    def update(self):
        self.life -= 1
        if self.life <= 0:
            self.kill()

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, angle, damage, b_type='normal', owner='player'):
        super().__init__()
        self.b_type = b_type
        self.owner = owner
        self.damage = damage
        self.speed = 14 if owner == 'player' else 6
        
        if b_type == 'fire':
            color = NEON_ORANGE
            size = 8
            self.damage *= 1.5
        elif owner == 'enemy':
            color = NEON_PINK
            size = 7
        else:
            color = NEON_BLUE
            size = 6
            
        self.image = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size, size), size)
        self.rect = self.image.get_rect(center=(x, y))
        
        self.vx = math.cos(angle) * self.speed
        self.vy = math.sin(angle) * self.speed
        self.life = 100

    def update(self):
        self.rect.x += self.vx
        self.rect.y += self.vy
        self.life -= 1
        if self.life <= 0 or not screen.get_rect().colliderect(self.rect):
            self.kill()

class Enemy(pygame.sprite.Sprite):
    def __init__(self, player, difficulty, enemy_type='normal'):
        super().__init__()
        self.type_data = ENEMY_TYPES.get(enemy_type, ENEMY_TYPES['normal'])
        self.enemy_type = enemy_type
        self.player = player
        self.angle = 0
        self.on_fire = False
        self.fire_effect = None
        
        size = self.type_data['size']
        self.original_image = pygame.Surface((size, size), pygame.SRCALPHA)
        color = self.type_data['color']
        center = size // 2
        
        if enemy_type == 'scout':
            points = [(center, 0), (0, size), (size, size)]
            pygame.draw.polygon(self.original_image, color, points)
        elif enemy_type == 'normal':
            points = [(center, 0), (size, center), (center, size), (0, center)]
            pygame.draw.polygon(self.original_image, color, points)
        elif enemy_type == 'tank':
            points = []
            for i in range(5):
                angle = math.radians(90 + i * 72)
                points.append((center + math.cos(angle) * (size//2), 
                              center + math.sin(angle) * (size//2)))
            pygame.draw.polygon(self.original_image, color, points)
        else:
            pygame.draw.circle(self.original_image, color, (center, center), size//2)
        
        self.image = self.original_image
        self.rect = self.image.get_rect()
        
        side = random.choice(['top', 'bottom', 'left', 'right'])
        if side == 'top': 
            self.rect.centerx = random.randint(0, WIDTH)
            self.rect.y = -40
        elif side == 'bottom': 
            self.rect.centerx = random.randint(0, WIDTH)
            self.rect.y = HEIGHT + 40
        elif side == 'left': 
            self.rect.x = -40
            self.rect.centery = random.randint(0, HEIGHT)
        else: 
            self.rect.x = WIDTH + 40
            self.rect.centery = random.randint(0, HEIGHT)
        
        self.hp = 30 * self.type_data['hp_mult'] * (1 + difficulty * 0.3)
        self.speed = self.type_data['speed'] * (1 + difficulty * 0.05)
        self.coin_value = self.type_data['coins']

    def rotate_towards_player(self):
        if self.player is None or self.player.rect is None:
            return
        
        dx = self.player.rect.centerx - self.rect.centerx
        dy = self.player.rect.centery - self.rect.centery
        self.angle = math.degrees(math.atan2(dy, dx)) - 90
        
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect(center=self.rect.center)

    def set_on_fire(self):
        if not self.on_fire:
            self.on_fire = True
            self.fire_effect = FireEffect(self)
            fire_effects.add(self.fire_effect)

    def update(self):
        if self.player is None or self.player.rect is None:
            return
            
        self.rotate_towards_player()
        
        dx = self.player.rect.centerx - self.rect.centerx
        dy = self.player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.rect.x += (dx / dist) * self.speed
            self.rect.y += (dy / dist) * self.speed

class Boss(pygame.sprite.Sprite):
    def __init__(self, player, difficulty, boss_number):
        super().__init__()
        self.size = 100
        self.original_image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        
        boss_darkness = min(100, boss_number * 20)
        boss_color = (max(50, 200 - boss_darkness), 50, max(100, 255 - boss_darkness))
        
        pygame.draw.circle(self.original_image, boss_color, (self.size//2, self.size//2), self.size//2)
        pygame.draw.circle(self.original_image, WHITE, (self.size//2, self.size//2), self.size//2, 4)
        pygame.draw.circle(self.original_image, WHITE, (35, 40), 12)
        pygame.draw.circle(self.original_image, WHITE, (65, 40), 12)
        pygame.draw.circle(self.original_image, BLACK, (35, 40), 5)
        pygame.draw.circle(self.original_image, BLACK, (65, 40), 5)
        
        if boss_number >= 3:
            pygame.draw.circle(self.original_image, NEON_RED, (self.size//2, self.size//2), self.size//2 + 5, 3)
        
        self.image = self.original_image
        self.rect = self.original_image.get_rect(center=(-100, HEIGHT//2))
        self.player = player
        self.boss_number = boss_number
        
        self.on_fire = False
        self.fire_effect = None
        
        self.speed = 1.2 + (boss_number * 0.15)
        self.hp = 800 + (difficulty * 150) + (boss_number * 200)
        self.max_hp = self.hp
        self.coin_value = 150 + (boss_number * 50)
        self.angle = 0
        
        self.attack_timer = 0
        self.attack_cooldown = max(60, 120 - (boss_number * 10))
        self.is_charging = False
        self.charge_target = None
        self.all_sprites_group = None
        self.enemy_bullets_group = None

    def get_attack(self):
        return random.choice([0, 1, 2])

    def rotate_towards_player(self):
        if self.player is None or self.player.rect is None:
            return
        
        dx = self.player.rect.centerx - self.rect.centerx
        dy = self.player.rect.centery - self.rect.centery
        self.angle = math.degrees(math.atan2(dy, dx)) - 90
        
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect(center=self.rect.center)

    def set_on_fire(self):
        if not self.on_fire:
            self.on_fire = True
            self.fire_effect = FireEffect(self)
            fire_effects.add(self.fire_effect)

    def update(self, all_sprites=None, bullets_group=None):
        if self.player is None or self.player.rect is None:
            return
        
        if all_sprites is not None:
            self.all_sprites_group = all_sprites
        if bullets_group is not None:
            self.enemy_bullets_group = bullets_group
            
        self.rotate_towards_player()
            
        if self.is_charging:
            if self.charge_target:
                dx = self.charge_target[0] - self.rect.centerx
                dy = self.charge_target[1] - self.rect.centery
                dist = math.hypot(dx, dy)
                if dist > 10:
                    self.rect.x += (dx / dist) * 8
                    self.rect.y += (dy / dist) * 8
                else:
                    self.is_charging = False
                    self.charge_target = None
            return

        dx = self.player.rect.centerx - self.rect.centerx
        dy = self.player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.rect.x += (dx / dist) * self.speed
            self.rect.y += (dy / dist) * self.speed

        self.attack_timer += 1
        if self.attack_timer >= self.attack_cooldown:
            self.attack_timer = 0
            if self.all_sprites_group is not None and self.enemy_bullets_group is not None:
                self.perform_attack(self.all_sprites_group, self.enemy_bullets_group)

    def perform_attack(self, all_sprites, bullets_group):
        attack_type = self.get_attack()
        
        if attack_type == 0:
            base_angle = math.atan2(self.player.rect.centery - self.rect.centery,
                                   self.player.rect.centerx - self.rect.centerx)
            spread = 3 + self.boss_number
            for i in range(-spread, spread + 1):
                angle = base_angle + i * 0.2
                b = Bullet(self.rect.centerx, self.rect.centery, angle, 15 + self.boss_number * 3, 'normal', 'enemy')
                all_sprites.add(b)
                bullets_group.add(b)
        elif attack_type == 1:
            self.is_charging = True
            self.charge_target = (self.player.rect.centerx, self.player.rect.centery)
        elif attack_type == 2:
            minion_count = 3 + self.boss_number
            for _ in range(minion_count):
                minion = Enemy(self.player, 1, 'scout')
                minion.rect.center = self.rect.center
                all_sprites.add(minion)
                enemies.add(minion)

class Player(pygame.sprite.Sprite):
    def __init__(self, color=NEON_BLUE):
        super().__init__()
        self.player_color = color
        self.original_image = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.polygon(self.original_image, color, [
            (20, 0), (0, 40), (40, 40)
        ])
        self.image = self.original_image
        self.rect = self.image.get_rect(center=(WIDTH//2, HEIGHT//2))
        
        self.speed = 5
        self.max_hp = 100
        self.hp = 100
        self.base_damage = 10
        self.coins = 0
        
        self.lvl_speed = 1
        self.lvl_hp = 1
        self.lvl_dmg = 1
        self.lvl_fire_rate = 1
        
        self.wpn_double = False
        self.wpn_fire = False
        self.wpn_rear = False
        
        self.fire_rate = 15
        self.fire_timer = 0

        self.costs = {
            'speed': 30, 'hp': 50, 'dmg': 60, 'fire_rate': 80,
            'double': 150, 'fire': 200, 'rear': 250
        }

    def rotate(self, mouse_pos):
        dx = mouse_pos[0] - self.rect.centerx
        dy = mouse_pos[1] - self.rect.centery
        angle = math.degrees(math.atan2(-dy, dx)) - 90
        self.image = pygame.transform.rotate(self.original_image, angle)
        self.rect = self.image.get_rect(center=self.rect.center)
        return math.atan2(dy, dx)

    def update(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] and self.rect.left > 0: self.rect.x -= self.speed
        if keys[pygame.K_d] and self.rect.right < WIDTH: self.rect.x += self.speed
        if keys[pygame.K_w] and self.rect.top > 0: self.rect.y -= self.speed
        if keys[pygame.K_s] and self.rect.bottom < HEIGHT: self.rect.y += self.speed
        
        if self.fire_timer > 0:
            self.fire_timer -= 1

    def shoot(self, angle, all_sprites, bullets):
        if self.fire_timer > 0:
            return False
        
        self.fire_timer = self.fire_rate
        damage = self.base_damage * (1 + self.lvl_dmg * 0.2)
        b_type = 'fire' if self.wpn_fire else 'normal'
        
        angles = [angle]
        if self.wpn_double:
            angles.extend([angle - 0.2, angle + 0.2])
        if self.wpn_rear:
            angles.append(angle + math.pi)
            if self.wpn_double:
                angles.extend([angle + math.pi - 0.2, angle + math.pi + 0.2])

        for a in angles:
            b = Bullet(self.rect.centerx, self.rect.centery, a, damage, b_type, 'player')
            all_sprites.add(b)
            bullets.add(b)
        return True

    def buy(self, item):
        if self.coins >= self.costs[item]:
            self.coins -= self.costs[item]
            self.costs[item] = int(self.costs[item] * 1.4)
            
            if item == 'speed': self.speed += 0.5; self.lvl_speed += 1
            elif item == 'hp': self.max_hp += 20; self.hp = self.max_hp; self.lvl_hp += 1
            elif item == 'dmg': self.lvl_dmg += 1
            elif item == 'fire_rate':
                self.fire_rate = max(3, self.fire_rate - 2)
                self.lvl_fire_rate += 1
            elif item == 'double': self.wpn_double = True
            elif item == 'fire': self.wpn_fire = True
            elif item == 'rear': self.wpn_rear = True
            return True
        return False

    def apply_cheat(self):
        self.lvl_speed = 10
        self.lvl_hp = 10
        self.lvl_dmg = 10
        self.lvl_fire_rate = 10
        self.speed = 5 + (10 * 0.5)
        self.max_hp = 10000
        self.hp = 10000
        self.base_damage = 10 * (1 + 10 * 0.2)
        self.fire_rate = 3
        self.wpn_double = True
        self.wpn_fire = True
        self.wpn_rear = True
        self.coins = 99999

all_sprites = pygame.sprite.Group()
bullets = pygame.sprite.Group()
enemies = pygame.sprite.Group()
coins_group = pygame.sprite.Group()
particles = pygame.sprite.Group()
enemy_bullets = pygame.sprite.Group()
fire_effects = pygame.sprite.Group()

background = Background()

running = True
game_state = "MENU"
game_over = False
score = 0
wave = 1
boss_count = 0

enemies_to_spawn = 0
spawn_timer = 0
wave_state = "WAIT"
wave_timer = 0
boss_active = False
boss_instance = None

mouse_held = False
selected_color_index = 0

cheat_input = ""
cheat_activated = False
cheat_message = ""
cheat_message_timer = 0

WAVE_COMPOSITION = [
    {'normal': 1.0},
    {'normal': 0.7, 'scout': 0.3},
    {'normal': 0.5, 'scout': 0.3, 'rusher': 0.2},
    {'normal': 0.4, 'tank': 0.3, 'scout': 0.3},
    {'BOSS': 1.0},
    {'tank': 0.4, 'rusher': 0.4, 'scout': 0.2},
    {'normal': 0.3, 'tank': 0.3, 'rusher': 0.4},
    {'scout': 0.5, 'rusher': 0.5},
    {'tank': 0.6, 'normal': 0.4},
    {'BOSS': 1.0},
]

font_ui = pygame.font.SysFont("Arial", 18, bold=True)
font_big = pygame.font.SysFont("Arial", 48, bold=True)
font_title = pygame.font.SysFont("Arial", 72, bold=True)

def get_enemy_for_wave(wave_num):
    if wave_num > len(WAVE_COMPOSITION):
        comp = {'normal': 0.3, 'tank': 0.3, 'scout': 0.2, 'rusher': 0.2}
    else:
        comp = WAVE_COMPOSITION[wave_num - 1]
    
    if 'BOSS' in comp:
        return 'BOSS'
    
    r = random.random()
    cumulative = 0
    for enemy_type, weight in comp.items():
        cumulative += weight
        if r <= cumulative:
            return enemy_type
    return 'normal'

def start_wave():
    global enemies_to_spawn, wave_state, boss_active, wave_timer, boss_instance
    wave_timer = 0
    enemy_type = get_enemy_for_wave(wave)
    
    if enemy_type == 'BOSS':
        wave_state = "BOSS"
        boss_active = True
        enemies_to_spawn = 1
    else:
        wave_state = "SPAWNING"
        enemies_to_spawn = 8 + (wave * 3)
    return True

def clear_all_sprites():
    all_sprites.empty()
    bullets.empty()
    enemies.empty()
    coins_group.empty()
    particles.empty()
    enemy_bullets.empty()
    fire_effects.empty()

def draw_menu():
    global cheat_message_timer, cheat_activated, cheat_message
    
    screen.fill(BLACK)
    background.draw(screen)
    
    title = font_title.render("NEON SURVIVOR", True, NEON_BLUE)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 60))
    
    color_text = font_big.render("SELECT COLOR", True, WHITE)
    screen.blit(color_text, (WIDTH//2 - color_text.get_width()//2, 160))
    
    button_width = 70
    button_height = 45
    start_x = WIDTH//2 - (len(PLAYER_COLORS) * (button_width + 8)) // 2
    
    for i, (name, color) in enumerate(PLAYER_COLORS):
        x = start_x + i * (button_width + 8)
        y = 230
        
        if i == selected_color_index:
            pygame.draw.rect(screen, WHITE, (x - 3, y - 3, button_width + 6, button_height + 6), 3)
        
        pygame.draw.rect(screen, color, (x, y, button_width, button_height))
        pygame.draw.rect(screen, WHITE, (x, y, button_width, button_height), 2)
        
        name_text = font_ui.render(name, True, WHITE)
        screen.blit(name_text, (x + button_width//2 - name_text.get_width()//2, y + button_height + 5))
    
    volume_text = font_big.render("VOLUME", True, WHITE)
    screen.blit(volume_text, (WIDTH//2 - volume_text.get_width()//2, 340))
    
    slider_width = 300
    slider_height = 20
    slider_x = WIDTH//2 - slider_width // 2
    slider_y = 390
    
    pygame.draw.rect(screen, GRAY, (slider_x, slider_y, slider_width, slider_height))
    fill_width = int(slider_width * music_volume)
    pygame.draw.rect(screen, NEON_GREEN, (slider_x, slider_y, fill_width, slider_height))
    pygame.draw.rect(screen, WHITE, (slider_x, slider_y, slider_width, slider_height), 2)
    knob_x = slider_x + fill_width - 10
    pygame.draw.circle(screen, WHITE, (int(knob_x), slider_y + slider_height//2), 12)
    
    vol_percent = font_ui.render(f"{int(music_volume * 100)}%", True, WHITE)
    screen.blit(vol_percent, (WIDTH//2 - vol_percent.get_width()//2, slider_y + 30))
    
    cheat_display = font_ui.render("*" * len(cheat_input), True, GRAY)
    screen.blit(cheat_display, (WIDTH//2 - 50, 560))
    
    if cheat_message_timer > 0:
        cheat_msg = font_big.render(cheat_message, True, NEON_GREEN)
        screen.blit(cheat_msg, (WIDTH//2 - cheat_msg.get_width()//2, 600))
        cheat_message_timer -= 1
    
    instr1 = font_ui.render("LEFT/RIGHT - Color | UP/DOWN - Volume", True, GRAY)
    instr2 = font_ui.render("ENTER - Start | ESC - Quit", True, GRAY)
    screen.blit(instr1, (WIDTH//2 - instr1.get_width()//2, 470))
    screen.blit(instr2, (WIDTH//2 - instr2.get_width()//2, 500))

def draw_shop_panel():
    panel_y = HEIGHT - 100
    pygame.draw.rect(screen, DARK_PANEL, (0, panel_y, WIDTH, 100))
    pygame.draw.line(screen, NEON_PURPLE, (0, panel_y), (WIDTH, panel_y), 2)
    
    t_stats = font_ui.render("CHARACTER [1-4]", True, NEON_BLUE)
    t_weap = font_ui.render("WEAPONS [5-7]", True, NEON_ORANGE)
    screen.blit(t_stats, (60, panel_y + 10))
    screen.blit(t_weap, (WIDTH//2 + 60, panel_y + 10))
    
    stats = [
        ('speed', f"SPD L{player.lvl_speed}", player.costs['speed'], True),
        ('hp', f"HP L{player.lvl_hp}", player.costs['hp'], True),
        ('dmg', f"DMG L{player.lvl_dmg}", player.costs['dmg'], True),
        ('fire_rate', f"RATE L{player.lvl_fire_rate}", player.costs['fire_rate'], True),
    ]
    weapons = [
        ('double', "DOUBLE", player.costs['double'], not player.wpn_double),
        ('fire', "FIRE", player.costs['fire'], not player.wpn_fire),
        ('rear', "REAR", player.costs['rear'], not player.wpn_rear),
    ]
    
    gap_stats = (WIDTH//2 - 150) // 4
    gap_weap = (WIDTH//2 - 150) // 3
    
    def draw_item(x, y, key, label, cost, active):
        color = NEON_GREEN if (player.coins >= cost and active) else GRAY
        if not active: color = (50, 50, 50)
        txt = font_ui.render(f"[{label}] {cost}", True, color)
        screen.blit(txt, (x, y))
        pygame.draw.rect(screen, color, (x-3, y-3, txt.get_width()+6, txt.get_height()+6), 2)

    for i, (key, label, cost, active) in enumerate(stats):
        draw_item(60 + i*gap_stats, panel_y + 35, key, label, cost, active)
    for i, (key, label, cost, active) in enumerate(weapons):
        draw_item(WIDTH//2 + 60 + i*gap_weap, panel_y + 35, key, label, cost, active)

def draw_boss_hp_top(boss):
    if boss is None:
        return
    
    bar_width = 400
    bar_height = 20
    x = WIDTH//2 - bar_width // 2
    y = 60
    
    pygame.draw.rect(screen, GRAY, (x, y, bar_width, bar_height))
    hp_percent = max(0, boss.hp / boss.max_hp)
    pygame.draw.rect(screen, NEON_RED, (x, y, bar_width * hp_percent, bar_height))
    pygame.draw.rect(screen, WHITE, (x, y, bar_width, bar_height), 3)
    
    boss_text = font_ui.render(f"BOSS {boss.boss_number} - {int(boss.hp)}/{boss.max_hp}", True, WHITE)
    screen.blit(boss_text, (WIDTH//2 - boss_text.get_width()//2, y - 22))

def toggle_fullscreen():
    global screen, current_fullscreen, WIDTH, HEIGHT
    
    if not current_fullscreen:
        INFO = pygame.display.Info()
        WIDTH, HEIGHT = INFO.current_w, INFO.current_h
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
        current_fullscreen = True
    else:
        WIDTH, HEIGHT = 1280, 720
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        current_fullscreen = False
    
    if game_state == "PLAYING":
        player.rect.center = (WIDTH//2, HEIGHT//2)

while running:
    clock.tick(FPS)
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            
            if event.key == pygame.K_F11:
                toggle_fullscreen()
            
            if game_state == "MENU":
                if event.key == pygame.K_BACKSPACE:
                    cheat_input = cheat_input[:-1]
                elif event.unicode and event.unicode.isalpha():
                    cheat_input += event.unicode.upper()
                    if cheat_input.endswith("HESOYAM"):
                        cheat_activated = True
                        cheat_message = "CHEAT ACTIVATED!"
                        cheat_message_timer = 180
                        cheat_input = ""
                
                if event.key == pygame.K_LEFT:
                    selected_color_index = (selected_color_index - 1) % len(PLAYER_COLORS)
                if event.key == pygame.K_RIGHT:
                    selected_color_index = (selected_color_index + 1) % len(PLAYER_COLORS)
                if event.key == pygame.K_UP:
                    music_volume = min(1.0, music_volume + 0.1)
                    pygame.mixer.music.set_volume(music_volume)
                if event.key == pygame.K_DOWN:
                    music_volume = max(0.0, music_volume - 0.1)
                    pygame.mixer.music.set_volume(music_volume)
                if event.key == pygame.K_RETURN:
                    clear_all_sprites()
                    game_state = "PLAYING"
                    player = Player(PLAYER_COLORS[selected_color_index][1])
                    if cheat_activated:
                        player.apply_cheat()
                    all_sprites.add(player)
                    score = 0
                    wave = 1
                    boss_count = 0
                    game_over = False
                    start_wave()
            
            if game_state == "PLAYING" and not game_over and wave_state == "WAIT":
                if event.key == pygame.K_1: player.buy('speed')
                if event.key == pygame.K_2: player.buy('hp')
                if event.key == pygame.K_3: player.buy('dmg')
                if event.key == pygame.K_4: player.buy('fire_rate')
                if event.key == pygame.K_5: player.buy('double')
                if event.key == pygame.K_6: player.buy('fire')
                if event.key == pygame.K_7: player.buy('rear')
            
            if game_state == "GAME_OVER" and event.key == pygame.K_SPACE:
                clear_all_sprites()
                game_state = "MENU"
                game_over = False
                cheat_input = ""
        
        if game_state == "MENU" and event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mx, my = pygame.mouse.get_pos()
                slider_x = WIDTH//2 - 150
                slider_y = 390
                slider_width = 300
                if slider_x <= mx <= slider_x + slider_width and slider_y <= my <= slider_y + 20:
                    music_volume = max(0, min(1, (mx - slider_x) / slider_width))
                    pygame.mixer.music.set_volume(music_volume)
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and game_state == "PLAYING" and not game_over:
            mouse_held = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            mouse_held = False
    
    if game_state == "MENU":
        draw_menu()
    
    elif game_state == "PLAYING":
        background.update()
        background.draw(screen)
        
        if not game_over:
            if wave_state in ["SPAWNING", "BOSS"]:
                spawn_timer += 1
                interval = 30 if wave_state == "SPAWNING" else 150
                
                if spawn_timer >= interval and enemies_to_spawn > 0:
                    if wave_state == "BOSS":
                        boss_count += 1
                        boss = Boss(player, wave, boss_count)
                        boss_instance = boss
                        all_sprites.add(boss)
                        enemies.add(boss)
                    else:
                        e_type = get_enemy_for_wave(wave)
                        enemy = Enemy(player, wave * 0.5, e_type)
                        all_sprites.add(enemy)
                        enemies.add(enemy)
                    
                    enemies_to_spawn -= 1
                    spawn_timer = 0
                
                if enemies_to_spawn <= 0 and len(enemies) == 0:
                    wave_state = "WAIT"
                    wave_timer = 0
                    wave += 1
                    boss_active = False
                    boss_instance = None
            
            elif wave_state == "WAIT":
                wave_timer += 1
                if wave_timer >= 300:
                    start_wave()

            if mouse_held and wave_state != "WAIT":
                angle = player.rotate(pygame.mouse.get_pos())
                player.shoot(angle, all_sprites, bullets)
            else:
                player.rotate(pygame.mouse.get_pos())

            player.update()
            
            for enemy in list(enemies):
                if isinstance(enemy, Boss):
                    enemy.update(all_sprites, enemy_bullets)
                else:
                    enemy.update()
            
            particles.update()
            coins_group.update()
            bullets.update()
            enemy_bullets.update()
            fire_effects.update()

            hits = pygame.sprite.groupcollide(enemies, bullets, False, True)
            for enemy, bullet_list in hits.items():
                for bullet in bullet_list:
                    enemy.hp -= bullet.damage
                    
                    if bullet.b_type == 'fire' and hasattr(enemy, 'on_fire') and not enemy.on_fire:
                        enemy.set_on_fire()
                    
                    if random.random() > 0.7:
                        particles.add(Particle(bullet.rect.x, bullet.rect.y, bullet.image.get_at((5,5))))
                    
                    if enemy.hp <= 0:
                        score += 100 if isinstance(enemy, Boss) else 15
                        for _ in range(15 if isinstance(enemy, Boss) else 5):
                            col = enemy.type_data['color'] if hasattr(enemy, 'type_data') else NEON_PURPLE
                            particles.add(Particle(enemy.rect.centerx, enemy.rect.centery, col))
                        c = Coin(enemy.rect.centerx, enemy.rect.centery, enemy.coin_value)
                        coins_group.add(c)
                        all_sprites.add(c)
                        enemy.kill()
                        if isinstance(enemy, Boss):
                            boss_active = False
                            boss_instance = None

            hits_player_bullets = pygame.sprite.spritecollide(player, enemy_bullets, True)
            for b in hits_player_bullets:
                player.hp -= b.damage

            for c in pygame.sprite.spritecollide(player, coins_group, True):
                player.coins += c.value
                score += 1

            if pygame.sprite.spritecollide(player, enemies, False):
                player.hp -= 1
                if player.hp <= 0:
                    game_over = True
                    game_state = "GAME_OVER"
                    clear_all_sprites()

            all_sprites.draw(screen)
            particles.draw(screen)
            fire_effects.draw(screen)
            
            draw_boss_hp_top(boss_instance)
            
            pygame.draw.rect(screen, DARK_PANEL, (0, 0, WIDTH, 50))
            pygame.draw.line(screen, NEON_PURPLE, (0, 50), (WIDTH, 50), 2)
            
            screen.blit(font_ui.render(f"WAVE {wave}", True, NEON_PINK), (30, 15))
            screen.blit(font_ui.render(f"HP: {int(player.hp)}/{player.max_hp}", True, NEON_GREEN), (180, 15))
            screen.blit(font_ui.render(f"SCORE: {score}", True, WHITE), (WIDTH//2 - 60, 15))
            screen.blit(font_ui.render(f"COINS: {player.coins}", True, NEON_GOLD), (WIDTH - 150, 15))
            
            status_text = ""
            status_col = WHITE
            if wave_state == "SPAWNING":
                status_text = f"Enemies: {enemies_to_spawn + len(enemies)}"
            elif wave_state == "BOSS":
                status_text = "BOSS FIGHT"
                status_col = NEON_PURPLE
            elif wave_state == "WAIT":
                status_text = f"SHOP: {5 - wave_timer//60}s"
                status_col = NEON_GREEN
            screen.blit(font_ui.render(status_text, True, status_col), (WIDTH//2 - 60, 35))

            if wave_state == "WAIT":
                draw_shop_panel()
                hint = font_ui.render("[1-7] Buy | [F11] Fullscreen | [ESC] Quit", True, GRAY)
                screen.blit(hint, (WIDTH//2 - 160, HEIGHT - 35))
            else:
                s = pygame.Surface((WIDTH, 100), pygame.SRCALPHA)
                s.fill((0,0,0, 180))
                screen.blit(s, (0, HEIGHT-100))
                screen.blit(font_ui.render("SHOP CLOSED - FIGHT!", True, GRAY), (WIDTH//2 - 90, HEIGHT - 55))

        else:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            screen.blit(overlay, (0, 0))
            
            screen.blit(font_big.render("GAME OVER", True, NEON_RED), (WIDTH//2 - 160, HEIGHT//2 - 80))
            screen.blit(font_ui.render(f"Reached Wave {wave}", True, WHITE), (WIDTH//2 - 80, HEIGHT//2 + 20))
            screen.blit(font_ui.render(f"Final Score: {score}", True, NEON_GOLD), (WIDTH//2 - 80, HEIGHT//2 + 55))
            screen.blit(font_ui.render("[SPACE] Menu | [ESC] Quit", True, WHITE), (WIDTH//2 - 110, HEIGHT//2 + 100))
    
    elif game_state == "GAME_OVER":
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        
        screen.blit(font_big.render("GAME OVER", True, NEON_RED), (WIDTH//2 - 160, HEIGHT//2 - 80))
        screen.blit(font_ui.render(f"Reached Wave {wave}", True, WHITE), (WIDTH//2 - 80, HEIGHT//2 + 20))
        screen.blit(font_ui.render(f"Final Score: {score}", True, NEON_GOLD), (WIDTH//2 - 80, HEIGHT//2 + 55))
        screen.blit(font_ui.render("[SPACE] Menu | [ESC] Quit", True, WHITE), (WIDTH//2 - 110, HEIGHT//2 + 100))

    pygame.display.flip()

pygame.quit()
sys.exit()