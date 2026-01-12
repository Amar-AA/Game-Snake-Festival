import asyncio
import pygame
import random
import math
import colorsys
import os
from enum import Enum
from collections import namedtuple

# --- INISIALISASI ---
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
pygame.mixer.init()

# --- KONFIGURASI FONT ---
font_score = pygame.font.Font(None, 28)
font_gameover = pygame.font.Font(None, 50)
font_instruction = pygame.font.Font(None, 24)
font_floating = pygame.font.Font(None, 30) 
font_bonus = pygame.font.Font(None, 35)
font_pause = pygame.font.Font(None, 60)
font_btn = pygame.font.Font(None, 40)

class Direction(Enum):
    RIGHT = 1
    LEFT = 2
    UP = 3
    DOWN = 4

Point = namedtuple('Point', 'x, y')

# --- WARNA DASAR ---
WHITE = (255, 255, 255)
BLACK = (15, 15, 25) 
RED_TEXT = (255, 50, 50)
GRAY_TEXT = (200, 200, 200)
SNAKE_MAIN = (50, 205, 50)
SNAKE_ACCENT = (34, 139, 34)
ENEMY_MAIN = (138, 43, 226)
ENEMY_ACCENT = (75, 0, 130)
APPLE_RED = (220, 20, 60)
GOLD_COLOR = (255, 215, 0)
OVERLAY_COLOR = (0, 0, 0, 180)
BUTTON_COLOR = (255, 255, 255, 80)

BLOCK_SIZE = 20
RADIUS = BLOCK_SIZE // 2
INITIAL_SPEED = 5
NUM_APPLES = 3
SWIPE_THRESHOLD = 20 

# --- SOUND MANAGER ---
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.music_loaded = False
        
        self.sound_files = {
            'eat': 'eat.wav',
            'powerup': 'powerup.wav',
            'crash': 'crash.wav'
        }
        self.bgm_file = 'bgm.wav' 

        print("--- Memuat Audio ---")
        for name, filename in self.sound_files.items():
            if os.path.exists(filename):
                try:
                    self.sounds[name] = pygame.mixer.Sound(filename)
                    self.sounds[name].set_volume(0.5) 
                    print(f"[OK] {filename} loaded.")
                except Exception as e:
                    print(f"[ERROR] Gagal load {filename}: {e}")

        if os.path.exists(self.bgm_file):
            try:
                pygame.mixer.music.load(self.bgm_file)
                pygame.mixer.music.set_volume(0.3)
                self.music_loaded = True
                print(f"[OK] {self.bgm_file} loaded.")
            except Exception as e:
                print(f"[ERROR] Gagal load musik: {e}")

    def play_sfx(self, name):
        if name in self.sounds:
            try: self.sounds[name].play()
            except: pass

    def play_music(self):
        if self.music_loaded:
            try: pygame.mixer.music.play(-1)
            except: pass

    def stop_music(self):
        if self.music_loaded: pygame.mixer.music.stop()
            
    def pause_music(self, is_paused):
        if self.music_loaded:
            if is_paused: pygame.mixer.music.pause()
            else: pygame.mixer.music.unpause()


# --- VISUAL EFFECTS ---
class FloatingText:
    def __init__(self, x, y, text, color):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = 30
        self.y_speed = 1.5

    def update(self):
        self.y -= self.y_speed
        self.life -= 1

    def draw(self, surface, offset_x=0, offset_y=0):
        if self.life > 0:
            alpha = min(255, self.life * 10)
            txt_surf = font_floating.render(self.text, True, self.color)
            txt_surf.set_alpha(alpha)
            surface.blit(txt_surf, (self.x + offset_x, self.y + offset_y))

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(3, 7)
        self.life = random.randint(20, 40)
        self.vx = random.uniform(-5, 5)
        self.vy = random.uniform(-5, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.size -= 0.2

    def draw(self, surface, offset_x=0, offset_y=0):
        if self.life > 0 and self.size > 0:
            s = pygame.Surface((int(self.size*2), int(self.size*2)), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, 150), (int(self.size), int(self.size)), int(self.size))
            surface.blit(s, (int(self.x) + offset_x, int(self.y) + offset_y))

# --- MAIN GAME CLASS ---

class SnakeGameFestival:

    def __init__(self, w=640, h=480):
        self.w = w
        self.h = h
        self.display = pygame.display.set_mode((self.w, self.h))
        pygame.display.set_caption('Snake FESTIVAL: Mobile Edition')
        self.clock = pygame.time.Clock()
        
        self.audio = SoundManager()
        self.touch_start_pos = None

        # Layout Tombol (D-PAD)
        btn_size = 50
        margin = 10
        start_x = self.w - (btn_size * 3) - margin
        start_y = self.h - (btn_size * 3) - margin
        
        self.btn_up = pygame.Rect(start_x + btn_size, start_y, btn_size, btn_size)
        self.btn_down = pygame.Rect(start_x + btn_size, start_y + (btn_size*2), btn_size, btn_size)
        self.btn_left = pygame.Rect(start_x, start_y + btn_size, btn_size, btn_size)
        self.btn_right = pygame.Rect(start_x + (btn_size*2), start_y + btn_size, btn_size, btn_size)
        
        self.reset()
        self.audio.play_music()

    def reset(self):
        self.direction = Direction.RIGHT
        self.head = Point(self.w/2, self.h/2)
        self.snake = [self.head,
                      Point(self.head.x-BLOCK_SIZE, self.head.y),
                      Point(self.head.x-(2*BLOCK_SIZE), self.head.y)]
        
        self.enemy_direction = Direction.DOWN
        self.enemy_head = Point(BLOCK_SIZE * 3, BLOCK_SIZE * 3)
        self.enemy_body = [self.enemy_head,
                           Point(self.enemy_head.x, self.enemy_head.y-BLOCK_SIZE),
                           Point(self.enemy_head.x, self.enemy_head.y-(2*BLOCK_SIZE))]

        self.score = 0
        self.level = 1
        self.current_speed = INITIAL_SPEED
        self.game_over = False 
        self.paused = False
        
        self.gold_apple = None
        self.gold_timer = 0
        self.foods = [] 
        self._place_food()
        
        self.particles = []
        self.floating_texts = []
        self.shake_timer = 0
        self.frenzy_timer = 0
        self.hue = 0 
        
        self.audio.play_music()

    def _get_theme_colors(self):
        theme_idx = (self.level - 1) // 10
        themes = [
            ((15, 15, 25), (30, 30, 40)),      # 0. Klasik
            ((10, 25, 10), (30, 60, 30)),      # 1. Hutan
            ((30, 10, 10), (70, 30, 30)),      # 2. Mars
            ((0, 10, 30), (0, 40, 80)),        # 3. Laut
            ((20, 0, 30), (60, 0, 80)),        # 4. Cyberpunk
        ]
        if theme_idx >= len(themes):
            theme_idx = len(themes) - 1
        return themes[theme_idx]

    def _place_food(self):
        while len(self.foods) < NUM_APPLES:
            x = random.randint(0, (self.w-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
            y = random.randint(0, (self.h-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
            food = Point(x, y)
            occupied = self.snake + self.enemy_body + self.foods
            if self.gold_apple: occupied.append(self.gold_apple)
            
            if food not in occupied:
                self.foods.append(food)

    def _spawn_gold_apple(self):
        if self.gold_apple is None and random.random() < 0.015: 
            while True:
                x = random.randint(0, (self.w-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
                y = random.randint(0, (self.h-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
                pt = Point(x, y)
                occupied = self.snake + self.enemy_body + self.foods
                if pt not in occupied:
                    self.gold_apple = pt
                    self.gold_timer = 150 
                    break

    def _handle_input_change(self, new_dir):
        if new_dir == Direction.RIGHT and self.direction != Direction.LEFT:
            self.direction = Direction.RIGHT
        elif new_dir == Direction.LEFT and self.direction != Direction.RIGHT:
            self.direction = Direction.LEFT
        elif new_dir == Direction.UP and self.direction != Direction.DOWN:
            self.direction = Direction.UP
        elif new_dir == Direction.DOWN and self.direction != Direction.UP:
            self.direction = Direction.DOWN

    def play_step(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return True, self.score
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE or event.key == pygame.K_p:
                    self.paused = not self.paused
                    self.audio.pause_music(self.paused)
                
                if not self.paused:
                    if event.key == pygame.K_LEFT: self._handle_input_change(Direction.LEFT)
                    elif event.key == pygame.K_RIGHT: self._handle_input_change(Direction.RIGHT)
                    elif event.key == pygame.K_UP: self._handle_input_change(Direction.UP)
                    elif event.key == pygame.K_DOWN: self._handle_input_change(Direction.DOWN)

            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                button_pressed = False
                if not self.paused:
                    if self.btn_up.collidepoint(pos):
                        self._handle_input_change(Direction.UP)
                        button_pressed = True
                    elif self.btn_down.collidepoint(pos):
                        self._handle_input_change(Direction.DOWN)
                        button_pressed = True
                    elif self.btn_left.collidepoint(pos):
                        self._handle_input_change(Direction.LEFT)
                        button_pressed = True
                    elif self.btn_right.collidepoint(pos):
                        self._handle_input_change(Direction.RIGHT)
                        button_pressed = True

                if not button_pressed:
                    self.touch_start_pos = pos
                    if self.paused: 
                        self.paused = False
                        self.audio.pause_music(False)
                        self.touch_start_pos = None

            if event.type == pygame.MOUSEBUTTONUP:
                if self.touch_start_pos and not self.paused:
                    end_pos = pygame.mouse.get_pos()
                    dx = end_pos[0] - self.touch_start_pos[0]
                    dy = end_pos[1] - self.touch_start_pos[1]
                    
                    if abs(dx) > SWIPE_THRESHOLD or abs(dy) > SWIPE_THRESHOLD:
                        if abs(dx) > abs(dy):
                            if dx > 0: self._handle_input_change(Direction.RIGHT)
                            else: self._handle_input_change(Direction.LEFT)
                        else:
                            if dy > 0: self._handle_input_change(Direction.DOWN)
                            else: self._handle_input_change(Direction.UP)
                    self.touch_start_pos = None

        if self.paused:
            self._update_ui()
            self.clock.tick(self.current_speed)
            return self.game_over, self.score

        self._move(self.direction)
        self.snake.insert(0, self.head)
        self._move_enemy()
        self._spawn_gold_apple()

        if self.gold_apple:
            self.gold_timer -= 1
            if self.gold_timer <= 0: self.gold_apple = None
            
        if self.frenzy_timer > 0:
            self.frenzy_timer -= 1
            self._magnet_food()

        if self.shake_timer > 0:
            self.shake_timer -= 1

        for p in self.particles: p.update()
        self.particles = [p for p in self.particles if p.life > 0]
        
        for ft in self.floating_texts: ft.update()
        self.floating_texts = [ft for ft in self.floating_texts if ft.life > 0]

        reward = 0

        if self.head in self.snake[1:] or self.head in self.enemy_body:
            self.game_over = True
            reward = -10
            self.shake_timer = 20
            self.audio.play_sfx('crash') 
            self.audio.stop_music()

        if self.game_over:
            self.score += reward
            self._update_ui()
            return self.game_over, self.score

        ate = False
        eat_index = -1
        for i, food in enumerate(self.foods):
            dist = math.hypot(self.head.x - food.x, self.head.y - food.y)
            if dist < BLOCK_SIZE:
                eat_index = i
                break
        
        if eat_index != -1:
            ate = True
            reward = 10
            del self.foods[eat_index]
            self._place_food()
            self._spawn_particles(self.head.x, self.head.y, APPLE_RED)
            self.floating_texts.append(FloatingText(self.head.x, self.head.y, "+10", WHITE))
            self.audio.play_sfx('eat')

        elif self.gold_apple and math.hypot(self.head.x - self.gold_apple.x, self.head.y - self.gold_apple.y) < BLOCK_SIZE:
            ate = True
            reward = 50
            self.gold_apple = None
            self.frenzy_timer = 150 
            self.shake_timer = 10   
            self._spawn_particles(self.head.x, self.head.y, GOLD_COLOR, count=20)
            self.floating_texts.append(FloatingText(self.head.x, self.head.y, "FRENZY!!", GOLD_COLOR))
            self.audio.play_sfx('powerup')

        if ate:
            self.score += reward
            self.level = 1 + (self.score // 50)
            self.current_speed = INITIAL_SPEED + (self.level - 1)
        else:
            self.snake.pop()

        self._update_ui()
        self.clock.tick(self.current_speed)
        return self.game_over, self.score

    def _magnet_food(self):
        new_foods = []
        for food in self.foods:
            fx, fy = food.x, food.y
            if fx < self.head.x: fx += 2
            elif fx > self.head.x: fx -= 2
            if fy < self.head.y: fy += 2
            elif fy > self.head.y: fy -= 2
            new_foods.append(Point(fx, fy))
        self.foods = new_foods

    def _spawn_particles(self, x, y, color, count=10):
        for _ in range(count):
            self.particles.append(Particle(x + RADIUS, y + RADIUS, color))

    def _move(self, direction):
        x = self.head.x
        y = self.head.y
        if direction == Direction.RIGHT: x += BLOCK_SIZE
        elif direction == Direction.LEFT: x -= BLOCK_SIZE
        elif direction == Direction.DOWN: y += BLOCK_SIZE
        elif direction == Direction.UP: y -= BLOCK_SIZE
        
        if x >= self.w: x = 0
        elif x < 0: x = self.w - BLOCK_SIZE
        if y >= self.h: y = 0
        elif y < 0: y = self.h - BLOCK_SIZE
            
        self.head = Point(x, y)

    def _move_enemy(self):
        possible = [Direction.RIGHT, Direction.LEFT, Direction.UP, Direction.DOWN]
        safe = []
        for d in possible:
            tx, ty = self.enemy_head.x, self.enemy_head.y
            if d == Direction.RIGHT: tx += BLOCK_SIZE
            elif d == Direction.LEFT: tx -= BLOCK_SIZE
            elif d == Direction.DOWN: ty += BLOCK_SIZE
            elif d == Direction.UP: ty -= BLOCK_SIZE
            
            if tx >= self.w: tx = 0
            elif tx < 0: tx = self.w - BLOCK_SIZE
            if ty >= self.h: ty = 0
            elif ty < 0: ty = self.h - BLOCK_SIZE
            
            if Point(tx, ty) not in self.enemy_body: safe.append(d)

        move = self.enemy_direction
        if safe:
            if self.enemy_direction in safe and random.random() < 0.8: pass
            else: move = random.choice(safe)
        self.enemy_direction = move
        
        x, y = self.enemy_head.x, self.enemy_head.y
        if move == Direction.RIGHT: x += BLOCK_SIZE
        elif move == Direction.LEFT: x -= BLOCK_SIZE
        elif move == Direction.DOWN: y += BLOCK_SIZE
        elif move == Direction.UP: y -= BLOCK_SIZE
        
        if x >= self.w: x = 0
        elif x < 0: x = self.w - BLOCK_SIZE
        if y >= self.h: y = 0
        elif y < 0: y = self.h - BLOCK_SIZE
        
        self.enemy_head = Point(x, y)
        self.enemy_body.insert(0, self.enemy_head)
        
        ate = False
        for i, f in enumerate(self.foods):
            if math.hypot(x-f.x, y-f.y) < BLOCK_SIZE:
                del self.foods[i]
                self._place_food()
                ate = True
                break
        
        if not ate:
            self.enemy_body.pop()

    def _get_rainbow_color(self, offset=0):
        h = (self.hue + offset) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 1.0, 1.0)
        return (int(r*255), int(g*255), int(b*255))

    def _draw_button(self, rect, text):
        s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.circle(s, BUTTON_COLOR, (rect.width//2, rect.height//2), rect.width//2)
        txt = font_btn.render(text, True, (255, 255, 255))
        txt_rect = txt.get_rect(center=(rect.width//2, rect.height//2))
        s.blit(txt, txt_rect)
        self.display.blit(s, (rect.x, rect.y))

    def _draw_styled_snake(self, body, main_color, accent_color, is_player=True, shake_x=0, shake_y=0):
        if not body: return
        
        for i in range(len(body) - 1):
            curr = body[i]
            prev = body[i+1]
            cx, cy = curr.x + RADIUS + shake_x, curr.y + RADIUS + shake_y
            px, py = prev.x + RADIUS + shake_x, prev.y + RADIUS + shake_y
            
            color_to_use = main_color
            if is_player and self.frenzy_timer > 0:
                color_to_use = self._get_rainbow_color(i * 0.05)

            if math.hypot(cx-px, cy-py) > BLOCK_SIZE * 1.5:
                pygame.draw.circle(self.display, color_to_use, (int(cx), int(cy)), RADIUS)
                pygame.draw.circle(self.display, color_to_use, (int(px), int(py)), RADIUS)
                continue

            pygame.draw.line(self.display, color_to_use, (cx, cy), (px, py), BLOCK_SIZE)
            pygame.draw.circle(self.display, color_to_use, (int(cx), int(cy)), RADIUS)

        head = body[0]
        hx, hy = int(head.x + RADIUS + shake_x), int(head.y + RADIUS + shake_y)
        head_color = accent_color
        if is_player and self.frenzy_timer > 0: head_color = WHITE
        
        pygame.draw.circle(self.display, head_color, (hx, hy), RADIUS + 1)
        
        direction = self.direction if is_player else self.enemy_direction
        
        # --- FITUR MAHKOTA (LEVEL 20+) ---
        if is_player and self.level >= 20:
            # Koordinat mahkota dihitung relatif terhadap pusat kepala (hx, hy)
            # Menggambar mahkota sederhana berbentuk 'W' di atas kepala
            crown_color = (255, 215, 0) # Emas
            off_y = hy - RADIUS - 2
            
            # Titik-titik polygon mahkota (segitiga bergigi)
            points = [
                (hx - 7, off_y),          # Kiri Bawah
                (hx - 7, off_y - 6),      # Puncak Kiri
                (hx - 3, off_y - 2),      # Lembah Kiri
                (hx, off_y - 9),          # Puncak Tengah
                (hx + 3, off_y - 2),      # Lembah Kanan
                (hx + 7, off_y - 6),      # Puncak Kanan
                (hx + 7, off_y)           # Kanan Bawah
            ]
            pygame.draw.polygon(self.display, crown_color, points)
            pygame.draw.lines(self.display, (0,0,0), True, points, 1) # Garis tepi hitam tipis

        # --- MATA ULAR ---
        eye_offset_x, eye_offset_y = 0, 0
        if direction == Direction.RIGHT: eye_offset_x = 4
        elif direction == Direction.LEFT: eye_offset_x = -4
        elif direction == Direction.UP: eye_offset_y = -4
        elif direction == Direction.DOWN: eye_offset_y = 4
        
        if direction in [Direction.UP, Direction.DOWN]:
            pygame.draw.circle(self.display, WHITE, (hx - 4, hy + eye_offset_y), 4)
            pygame.draw.circle(self.display, WHITE, (hx + 4, hy + eye_offset_y), 4)
            pygame.draw.circle(self.display, BLACK, (hx - 4, hy + eye_offset_y), 2)
            pygame.draw.circle(self.display, BLACK, (hx + 4, hy + eye_offset_y), 2)
        else:
            pygame.draw.circle(self.display, WHITE, (hx + eye_offset_x, hy - 4), 4)
            pygame.draw.circle(self.display, WHITE, (hx + eye_offset_x, hy + 4), 4)
            pygame.draw.circle(self.display, BLACK, (hx + eye_offset_x, hy - 4), 2)
            pygame.draw.circle(self.display, BLACK, (hx + eye_offset_x, hy + 4), 2)

    def _update_ui(self):
        shake_x = 0
        shake_y = 0
        if self.shake_timer > 0:
            shake_x = random.randint(-4, 4)
            shake_y = random.randint(-4, 4)

        bg_theme_color, grid_theme_color = self._get_theme_colors()

        bg_color = bg_theme_color
        if self.frenzy_timer > 0:
            bg_h = (self.hue + 0.5) % 1.0 
            r, g, b = colorsys.hsv_to_rgb(bg_h, 0.4, 0.2)
            bg_color = (int(r*255), int(g*255), int(b*255))
        
        self.display.fill(bg_color)
        
        self.hue += 0.02
        if self.hue > 1: self.hue -= 1

        for x in range(0, self.w, BLOCK_SIZE):
            pygame.draw.line(self.display, grid_theme_color, (x + shake_x, 0), (x + shake_x, self.h))
        for y in range(0, self.h, BLOCK_SIZE):
            pygame.draw.line(self.display, grid_theme_color, (0, y + shake_y), (self.w, y + shake_y))

        for food in self.foods:
            pygame.draw.circle(self.display, APPLE_RED, (int(food.x+RADIUS+shake_x), int(food.y+RADIUS+shake_y)), RADIUS - 2)
        
        if self.gold_apple:
            blink = (self.gold_timer // 5) % 2 == 0
            c = GOLD_COLOR if blink else WHITE
            pygame.draw.circle(self.display, c, (int(self.gold_apple.x+RADIUS+shake_x), int(self.gold_apple.y+RADIUS+shake_y)), RADIUS+2)

        self._draw_styled_snake(self.enemy_body, ENEMY_MAIN, ENEMY_ACCENT, False, shake_x, shake_y)
        self._draw_styled_snake(self.snake, SNAKE_MAIN, SNAKE_ACCENT, True, shake_x, shake_y)

        for p in self.particles: p.draw(self.display, shake_x, shake_y)
        for ft in self.floating_texts: ft.draw(self.display, shake_x, shake_y)

        if not self.game_over and not self.paused:
            self._draw_button(self.btn_up, "^")
            self._draw_button(self.btn_down, "v")
            self._draw_button(self.btn_left, "<")
            self._draw_button(self.btn_right, ">")

        sc = font_score.render(f"Score: {self.score}", True, WHITE)
        lv = font_score.render(f"Level: {self.level}", True, GOLD_COLOR)
        controls = font_instruction.render("Tap Buttons / Swipe to Move", True, GRAY_TEXT)
        controls.set_alpha(150)
        
        self.display.blit(sc, (10, 10))
        self.display.blit(lv, (10, 35))
        self.display.blit(controls, (10, self.h - 30))
        
        if self.frenzy_timer > 0:
            frenzy_txt = font_bonus.render("!!! FRENZY MODE !!!", True, self._get_rainbow_color())
            rect = frenzy_txt.get_rect(center=(self.w//2, 40))
            self.display.blit(frenzy_txt, rect)
            
        # Pesan Saat Level 20 Tercapai (Opsional, hanya visualisasi teks jika mau)
        if self.level == 20 and not self.game_over and not self.paused and self.shake_timer > 0:
             king_txt = font_bonus.render("KING STATUS UNLOCKED!", True, GOLD_COLOR)
             self.display.blit(king_txt, king_txt.get_rect(center=(self.w//2, self.h//2)))

        if self.paused:
            overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            overlay.fill(OVERLAY_COLOR)
            self.display.blit(overlay, (0, 0))
            t = font_pause.render("PAUSED", True, WHITE)
            t2 = font_instruction.render("Tap / Press P to Resume", True, GRAY_TEXT)
            self.display.blit(t, t.get_rect(center=(self.w//2, self.h//2)))
            self.display.blit(t2, t2.get_rect(center=(self.w//2, self.h//2 + 50)))

        if self.game_over:
            overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            overlay.fill(OVERLAY_COLOR)
            self.display.blit(overlay, (0, 0))
            t1 = font_gameover.render("GAME OVER", True, RED_TEXT)
            t2 = font_instruction.render(f"Final Score: {self.score}", True, WHITE)
            t3 = font_instruction.render("Press [ENTER] or [TAP] to Restart", True, GOLD_COLOR)
            
            self.display.blit(t1, t1.get_rect(center=(self.w//2, self.h//2 - 30)))
            self.display.blit(t2, t2.get_rect(center=(self.w//2, self.h//2 + 20)))
            self.display.blit(t3, t3.get_rect(center=(self.w//2, self.h//2 + 60)))

        pygame.display.flip()

async def main():
    game = SnakeGameFestival()
    while True:
        game_over, score = game.play_step()
        
        if isinstance(game_over, bool) and not game_over and score is True:
             break
             
        if game_over:
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        return
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_q:
                            pygame.quit()
                            return
                        if event.key == pygame.K_RETURN:
                            game.reset()
                            waiting = False
                    if event.type == pygame.MOUSEBUTTONUP:
                        game.reset()
                        waiting = False
                
                await asyncio.sleep(0)
        
        await asyncio.sleep(0)

if __name__ == '__main__':
    asyncio.run(main())