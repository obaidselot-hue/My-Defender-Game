# defender_responsive.py
from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.graphics import Rectangle, Ellipse, Color
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
import random, math, os

# Optional for desktop testing (comment out on mobile)
# Window.size = (800, 480)

# ---------------- Responsive metrics ----------------
def R():
    w, h = float(Window.width), float(Window.height)
    return {
        'TOP_Y': int(h * 0.90),
        'CENTER_Y': int(h * 0.42),
        'BOTTOM_Y': int(h * 0.01),
        'MARGIN': max(2, int(min(w, h) * 0.01)),
        'PLAYER_W': int(w * 0.07),
        'PLAYER_H': int(h * 0.12),
        'BULLET_W': max(8, int(w * 0.018)),
        'BULLET_H': max(8, int(h * 0.035)),
        'BULLET_SPEED': max(8, int(w * 0.022)),
        'ENEMY_W': int(w * 0.08),
        'ENEMY_H': int(h * 0.10),
        'ENEMY_SPEED': max(3, int(w * 0.008)),
        'ENEMY_BULLET_W': max(6, int(w * 0.014)),
        'ENEMY_BULLET_H': max(6, int(h * 0.025)),
        'ENEMY_BULLET_SPEED': max(6, int(w * 0.018)),
        'PLAYER_SPEED': max(4, int(min(w, h) * 0.014)),
        'BTN_FONT': str(int(h * 0.03)) + 'sp',
        'HUD_FONT': str(int(h * 0.036)) + 'sp',
        'PAUSE_FONT': str(int(h * 0.052)) + 'sp',
    }

C = R()
def clamp(v, lo, hi): return max(lo, min(hi, v))

# ---------------- Starfield ----------------
class Star(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        s = random.randint(2, 4)
        self.size = (s, s)
        self.pos = (
            random.randint(0, int(Window.width)),
            random.randint(C['CENTER_Y'] + 5, C['TOP_Y'] - 5)
        )
        self.alpha = random.uniform(0.2, 1.0)
        self.twinkle_speed = random.uniform(0.004, 0.02)
        with self.canvas:
            self.color = Color(1, 1, 1, self.alpha)
            self.dot = Ellipse(pos=self.pos, size=self.size)

    def update(self, dt):
        self.alpha += self.twinkle_speed
        if self.alpha >= 1.0:
            self.alpha = 1.0; self.twinkle_speed *= -1
        elif self.alpha <= 0.1:
            self.alpha = 0.1; self.twinkle_speed *= -1
        self.color.a = self.alpha

class StarField(Widget):
    def __init__(self, num_stars=60, **kwargs):
        super().__init__(**kwargs)
        self.stars = []
        for _ in range(num_stars):
            s = Star()
            self.stars.append(s)
            self.add_widget(s)
        Clock.schedule_interval(self.update_stars, 0.05)
    def update_stars(self, dt):
        for s in self.stars:
            s.update(dt)

# ---------------- Player ----------------
class Player(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size = (C['PLAYER_W'], C['PLAYER_H'])
        self.pos = (C['MARGIN'] * 3, (C['CENTER_Y'] + C['TOP_Y']) / 2 - self.height / 2)
        self.velocity_x = 0
        self.velocity_y = 0

        with self.canvas:
            # boundary guides
            Color(1, 1, 0, 0.8)
            self.top_line = Rectangle(pos=(0, C['TOP_Y']), size=(Window.width, 1))
            self.bottom_line = Rectangle(pos=(0, C['BOTTOM_Y']), size=(Window.width, 1))
            self.center_line = Rectangle(pos=(0, C['CENTER_Y']), size=(Window.width, 1))

            # sprite or fallback rect
            sprite = os.path.join(os.path.dirname(__file__), 'images', 'self2.png')
            if os.path.exists(sprite):
                self.img = Rectangle(source=sprite, pos=self.pos, size=self.size)
            else:
                Color(0.6, 0.9, 1.0, 1)
                self.img = Rectangle(pos=self.pos, size=self.size)

    def update(self):
        new_x = self.x + self.velocity_x
        new_y = self.y + self.velocity_y
        max_y = C['TOP_Y'] - self.height - C['MARGIN']
        min_y = C['CENTER_Y'] + C['MARGIN']
        new_y = clamp(new_y, min_y, max_y)
        new_x = clamp(new_x, 0, Window.width - self.width)
        self.pos = (new_x, new_y)
        self.img.pos = self.pos

    def stop_x(self):
        self.velocity_x = 0
    def stop_y(self):
        self.velocity_y = 0
    def stop(self):
        self.stop_x(); self.stop_y()

    def rescale(self):
        self.size = (C['PLAYER_W'], C['PLAYER_H'])
        self.img.size = self.size
        self.top_line.pos = (0, C['TOP_Y'])
        self.bottom_line.pos = (0, C['BOTTOM_Y'])
        self.center_line.pos = (0, C['CENTER_Y'])
        self.top_line.size = (Window.width, 1)
        self.bottom_line.size = (Window.width, 1)
        self.center_line.size = (Window.width, 1)
        self.update()

# ---------------- Player Bullet ----------------
class Bullet(Widget):
    def __init__(self, x, y):
        super().__init__()
        self.size = (C['BULLET_W'], C['BULLET_H'])
        self.pos = (x, y)
        with self.canvas:
            Color(1, 1, 1, 1)
            img_path = os.path.join(os.path.dirname(__file__), 'defender', 'images', 'bullet.png')
            if os.path.exists(img_path):
                self.img = Rectangle(source=img_path, pos=self.pos, size=self.size)
            else:
                # white rectangle fallback
                self.img = Rectangle(pos=self.pos, size=self.size)
    def update(self):
        self.x += C['BULLET_SPEED']
        self.img.pos = self.pos

# ---------------- Enemy Bullet ----------------
class EnemyBullet(Widget):
    def __init__(self, x, y, vy=0, img_path=None, speed=None):
        super().__init__()
        self.size = (C['ENEMY_BULLET_W'], C['ENEMY_BULLET_H'])
        self.pos = (x, y)
        self.vy = vy
        self.speed = speed or C['ENEMY_BULLET_SPEED']
        with self.canvas:
            img_file = img_path if img_path and os.path.exists(img_path) else None
            if img_file:
                Color(1, 1, 1, 1)
                self.img = Rectangle(source=img_file, pos=self.pos, size=self.size)
            else:
                # draw red dot fallback
                Color(1, 0.2, 0.2, 1)
                self.img = Ellipse(pos=self.pos, size=(max(6, self.size[0]), max(6, self.size[1])))
                # store that it's an ellipse for updating pos/size
                self._is_ellipse = True
                return
        self._is_ellipse = False

    def update(self):
        self.x -= self.speed
        self.y += self.vy
        if getattr(self, '_is_ellipse', False):
            self.img.pos = self.pos
        else:
            self.img.pos = self.pos

# ---------------- Enemies (multiple types) ----------------
class EnemyBase(Widget):
    def __init__(self, x, y, w=None, h=None, speed=None, hp=1, points=10, fire_interval=(1.0,2.0), img_candidates=None):
        super().__init__()
        self.size = (w or C['ENEMY_W'], h or C['ENEMY_H'])
        self.pos = (x, y)
        self.speed = speed or C['ENEMY_SPEED']
        self.health = hp
        self.points = points
        self.fire_timer = random.uniform(*fire_interval)
        with self.canvas:
            src = ''
            if img_candidates:
                src = next((p for p in img_candidates if os.path.exists(p)), '')
            if src:
                Color(1,1,1,1)
                self.img = Rectangle(source=src, pos=self.pos, size=self.size)
            else:
                # fallback colored rect
                Color(random.uniform(0.4,1.0), random.uniform(0.4,1.0), random.uniform(0.4,1.0), 1)
                self.img = Rectangle(pos=self.pos, size=self.size)

    def update(self, dt=0):
        self.x -= self.speed
        self.img.pos = self.pos
        self.fire_timer -= dt
        return self.fire_timer <= 0

    def reset_fire_timer(self, low=0.8, high=2.0):
        self.fire_timer = random.uniform(low, high)

class ScoutEnemy(EnemyBase):
    # fast, low hp, more aggressive fire
    def __init__(self, x, y):
        img_candidates = [
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy_scout.png'),
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy.png')
        ]
        super().__init__(x, y, speed=int(C['ENEMY_SPEED']*1.6), hp=1, points=12, fire_interval=(0.6,1.4), img_candidates=img_candidates)

class ZigZagEnemy(EnemyBase):
    def __init__(self, x, y):
        img_candidates = [
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy_zig.png'),
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy1.png')
        ]
        super().__init__(x, y, speed=int(C['ENEMY_SPEED']*0.95), hp=1, points=10, fire_interval=(1.0,2.0), img_candidates=img_candidates)
        self.vy = random.choice([-1,1]) * max(2, int(C['PLAYER_SPEED'] * 0.6))
    def update(self, dt=0):
        fired = super().update(dt)
        ny = self.y + self.vy
        min_y = C['CENTER_Y'] + C['MARGIN']
        max_y = C['TOP_Y'] - self.height - C['MARGIN']
        if ny < min_y or ny > max_y:
            self.vy *= -1
            ny = clamp(ny, min_y, max_y)
        self.y = ny
        self.img.pos = self.pos
        return fired

class SineEnemy(EnemyBase):
    def __init__(self, x, y):
        img_candidates = [
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy_sine.png'),
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy2.png')
        ]
        super().__init__(x, y, speed=int(C['ENEMY_SPEED']*0.9), hp=1, points=11, fire_interval=(1.2,2.2), img_candidates=img_candidates)
        self.phase = random.uniform(0, 2*math.pi)
        self.amp = max(8, int(C['ENEMY_H'] * 0.6))
    def update(self, dt=0):
        fired = super().update(dt)
        self.phase += 0.12
        center_mid = (C['CENTER_Y'] + C['TOP_Y']) / 2.0
        ny = center_mid + self.amp * math.sin(self.phase)
        self.y = clamp(ny, C['CENTER_Y'] + C['MARGIN'], C['TOP_Y'] - self.height - C['MARGIN'])
        self.img.pos = self.pos
        return fired

class TankEnemy(EnemyBase):
    def __init__(self, x, y):
        img_candidates = [
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy_tank.png'),
            os.path.join(os.path.dirname(__file__), 'defender','images','enemy_big.png')
        ]
        super().__init__(x, y, speed=max(2, int(C['ENEMY_SPEED']*0.7)), w=int(C['ENEMY_W']*1.2), h=int(C['ENEMY_H']*1.2),
                         hp=3, points=30, fire_interval=(1.6,3.0), img_candidates=img_candidates)

# ---------------- Explosion (your class + fallback) ----------------
class Explosion(Image):
    def __init__(self, x, y, **kwargs):
        super().__init__(**kwargs)
        frames = []
        for base in ('images', os.path.join(os.path.dirname(__file__), 'defender','images')):
            candidates = [os.path.join(base, f"explosion{i}.png") for i in range(1,5)]
            if all(os.path.exists(p) for p in candidates):
                frames = candidates
                break
        self.frames = frames
        self.frame_index = 0
        self.size_hint = (None, None)
        self.size = (max(36, int(C['ENEMY_W']*0.9)), max(36, int(C['ENEMY_H']*0.9)))
        self.pos = (x - self.width/2, y - self.height/2)
        self.fallback = False
        if self.frames:
            self.source = self.frames[self.frame_index]
            Clock.schedule_interval(self.next_frame, 0.05)
        else:
            self.fallback = True
            self._life = 0.35
            with self.canvas:
                self._col = Color(1, 0.4, 0.1, 1)
                self._circle = Ellipse(pos=self.pos, size=self.size)
    def next_frame(self, dt):
        self.frame_index += 1
        if self.frame_index >= len(self.frames):
            if self.parent: self.parent.remove_widget(self)
            return False
        self.source = self.frames[self.frame_index]
    def update(self, dt):
        if self.fallback:
            self._life -= dt
            if self._life <= 0:
                if self.parent: self.parent.remove_widget(self)
                return
            a = max(0.0, self._life / 0.35)
            self._col.a = a
            s = (self.size[0] * (0.6 + 0.4 * a), self.size[1] * (0.6 + 0.4 * a))
            self._circle.size = s
            self._circle.pos = (self.center_x - s[0]/2, self.center_y - s[1]/2)

# ---------------- The Game ----------------
class Game(RelativeLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # background
        self.star_field = StarField(num_stars=80)
        self.add_widget(self.star_field)
        # player
        self.player = Player()
        self.add_widget(self.player)
        # groups
        self.bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.explosions = []
        # state
        self.score = 0
        self.max_health = 100
        self.health = self.max_health
        self.paused = False
        # sounds
        self.fire_sound = SoundLoader.load(os.path.join(os.path.dirname(__file__), 'defender','sounds','bulletsound1.mp3'))
        self.bg_music = SoundLoader.load(os.path.join(os.path.dirname(__file__), 'defender','sounds','bgmusic.mp3'))
        self.music_pos = 0.0
        self.is_muted = False
        if self.bg_music:
            try:
                self.bg_music.loop = True
                self.bg_music.play()
                try: self.music_pos = self.bg_music.get_pos() or 0.0
                except Exception: pass
            except Exception: pass
        # UI
        self.create_controls()
        self.create_hud()
        # loops
        Clock.schedule_interval(self.update, 1.0/60.0)
        Clock.schedule_interval(self.spawn_enemy, 1.6)
        Window.bind(on_resize=self.on_window_resize)

    # HUD
    def create_hud(self):
        self.score_lbl = Label(text=f"Score: {self.score}", size_hint=(None,None),
                               pos_hint={'x':0.02,'y':0.94}, font_size=C['HUD_FONT'])
        self.add_widget(self.score_lbl)
        self.health_group = Widget()
        self.add_widget(self.health_group)
        self.draw_health_bar()
        # pause overlay
        self.pause_overlay = Widget()
        with self.pause_overlay.canvas:
            Color(0,0,0,0.35)
            self.pause_rect = Rectangle(pos=(0,0), size=(Window.width, Window.height))
        self.pause_label = Label(text='PAUSED', font_size=C['PAUSE_FONT'], size_hint=(None,None),
                                 pos_hint={'center_x':0.5,'center_y':0.6})
        self.pause_overlay.add_widget(self.pause_label)
        self.pause_overlay.opacity = 0
        self.add_widget(self.pause_overlay)
        # audio & pause buttons
        top_frac = C['TOP_Y'] / float(Window.height)
        sound_on = os.path.join(os.path.dirname(__file__), 'defender','images','sound_on.png')
        sound_off = os.path.join(os.path.dirname(__file__), 'defender','images','sound_off.png')
        has_icons = os.path.exists(sound_on) and os.path.exists(sound_off)
        if has_icons:
            self.audio_btn = Button(size_hint=(0.08,0.08), pos_hint={'x':0.02,'y':top_frac+0.01},
                                    background_normal=sound_on, background_down=sound_on)
        else:
            self.audio_btn = Button(text='🔊', size_hint=(0.09,0.07), pos_hint={'x':0.02,'y':top_frac+0.01},
                                    font_size=C['HUD_FONT'])
        self.audio_btn.bind(on_release=self.toggle_audio)
        self.add_widget(self.audio_btn)
        self.pause_btn = Button(text='⏸', size_hint=(0.08,0.07), pos_hint={'x':0.90,'y':top_frac+0.01},
                                font_size=C['HUD_FONT'])
        self.pause_btn.bind(on_release=self.toggle_pause)
        self.add_widget(self.pause_btn)

    def draw_health_bar(self):
        self.health_group.canvas.clear()
        bar_w = int(Window.width * 0.30)
        bar_h = int(Window.height * 0.022)
        x = int(Window.width * 0.02)
        y = C['TOP_Y'] + int(Window.height * 0.03)
        pct = clamp(self.health / float(self.max_health), 0, 1)
        with self.health_group.canvas:
            Color(0.2,0.2,0.2,0.9)
            Rectangle(pos=(x,y), size=(bar_w, bar_h))
            Color(0.2 + 0.6*(1-pct), 0.2 + 0.6*pct, 0.2, 0.95)
            Rectangle(pos=(x,y), size=(bar_w * pct, bar_h))

    # Controls - press sets axis, release clears that axis only
    def create_controls(self):
        small_btn_hint = (0.10, 0.08)
        fire_btn_hint = (0.14, 0.10)
        font_sp = C['BTN_FONT']
        self.up_btn = Button(text="UP", size_hint=small_btn_hint, pos_hint={'x':0.17,'y':0.27},
                             font_size=font_sp, background_color=(0,1,0,0.9))
        self.down_btn = Button(text="DOWN", size_hint=small_btn_hint, pos_hint={'x':0.17,'y':0.07},
                               font_size=font_sp, background_color=(0,1,0,0.9))
        self.left_btn = Button(text="LEFT", size_hint=small_btn_hint, pos_hint={'x':0.10,'y':0.17},
                               font_size=font_sp, background_color=(0,1,0,0.9))
        self.right_btn = Button(text="RIGHT", size_hint=small_btn_hint, pos_hint={'x':0.24,'y':0.17},
                                font_size=font_sp, background_color=(0,1,0,0.9))
        self.fire_btn = Button(text="FIRE", size_hint=fire_btn_hint, pos_hint={'x':0.78,'y':0.12},
                               font_size=str(int(float(font_sp[:-2])*1.1)) + 'sp', background_color=(1,0,0,0.95))

        # press -> set axis; release -> clear that axis
        self.up_btn.bind(on_press=lambda *_: setattr(self.player, 'velocity_y', C['PLAYER_SPEED']),
                         on_release=lambda *_: setattr(self.player, 'velocity_y', 0))
        self.down_btn.bind(on_press=lambda *_: setattr(self.player, 'velocity_y', -C['PLAYER_SPEED']),
                           on_release=lambda *_: setattr(self.player, 'velocity_y', 0))
        self.left_btn.bind(on_press=lambda *_: setattr(self.player, 'velocity_x', -C['PLAYER_SPEED']),
                           on_release=lambda *_: setattr(self.player, 'velocity_x', 0))
        self.right_btn.bind(on_press=lambda *_: setattr(self.player, 'velocity_x', C['PLAYER_SPEED']),
                            on_release=lambda *_: setattr(self.player, 'velocity_x', 0))
        self.fire_btn.bind(on_press=self.fire_bullet)

        for b in (self.up_btn, self.down_btn, self.left_btn, self.right_btn, self.fire_btn):
            self.add_widget(b)

    # Audio / Pause
    def toggle_audio(self, *_):
        if not self.is_muted:
            try:
                if self.bg_music:
                    try:
                        pos = self.bg_music.get_pos()
                        if pos is not None: self.music_pos = pos
                    except Exception:
                        self.music_pos = 0.0
                    self.bg_music.stop()
            except Exception: pass
            self.is_muted = True
            off_icon = os.path.join(os.path.dirname(__file__), 'defender','images','sound_off.png')
            if os.path.exists(off_icon):
                self.audio_btn.background_normal = off_icon
                self.audio_btn.background_down = off_icon
            else:
                self.audio_btn.text = '🔇'
        else:
            try:
                if self.bg_music:
                    self.bg_music.play()
                    try: self.bg_music.seek(self.music_pos)
                    except Exception: pass
            except Exception: pass
            self.is_muted = False
            on_icon = os.path.join(os.path.dirname(__file__), 'defender','images','sound_on.png')
            if os.path.exists(on_icon):
                self.audio_btn.background_normal = on_icon
                self.audio_btn.background_down = on_icon
            else:
                self.audio_btn.text = '🔊'

    def toggle_pause(self, *_):
        self.paused = not self.paused
        self.pause_overlay.opacity = 1 if self.paused else 0
        self.pause_btn.text = '▶' if self.paused else '⏸'

    # Fire / spawn
    def fire_bullet(self, *_):
        bx = self.player.right + C['MARGIN']
        by = self.player.y + self.player.height * 0.38
        b = Bullet(bx, by)
        self.bullets.append(b)
        self.add_widget(b)
        if self.fire_sound:
            try: self.fire_sound.play()
            except Exception: pass

    def spawn_enemy(self, dt):
        if self.paused: return
        miny = C['CENTER_Y'] + C['MARGIN']
        maxy = C['TOP_Y'] - C['ENEMY_H'] - C['MARGIN']
        y = random.randint(miny, maxy)
        x = Window.width + C['ENEMY_W']
        r = random.random()
        # mix types from start
        if r < 0.28:
            e = ScoutEnemy(x, y)
        elif r < 0.56:
            e = ZigZagEnemy(x, y)
        elif r < 0.80:
            e = SineEnemy(x, y)
        else:
            e = TankEnemy(x, y)
        self.enemies.append(e)
        self.add_widget(e)

    # Main update
    def update(self, dt):
        if self.paused: return
        # player
        self.player.update()
        # player bullets
        for b in self.bullets[:]:
            b.update()
            if b.x > Window.width + 2*b.width:
                if b in self.bullets: self.bullets.remove(b)
                if b.parent: self.remove_widget(b)
        # enemies
        for e in self.enemies[:]:
            should_fire = e.update(dt)
            if e.right < -50:
                # removed when off-screen; no health penalty per your request
                if e in self.enemies: self.enemies.remove(e)
                if e.parent: self.remove_widget(e)
                continue
            if should_fire:
                self.enemy_fire(e)
                e.reset_fire_timer()
        # enemy bullets
        for eb in self.enemy_bullets[:]:
            eb.update()
            # out of bounds
            if eb.right < -40 or eb.top < C['CENTER_Y'] or eb.y > C['TOP_Y']:
                if eb in self.enemy_bullets: self.enemy_bullets.remove(eb)
                if eb.parent: self.remove_widget(eb)
                continue
            # hit player -> only time health reduces
            if self.aabb(eb, self.player):
                if eb in self.enemy_bullets: self.enemy_bullets.remove(eb)
                if eb.parent: self.remove_widget(eb)
                self.damage_player(10)
        # collisions: player bullets vs enemies
        for b in self.bullets[:]:
            for e in self.enemies[:]:
                if self.aabb(b, e):
                    cx, cy = e.x + e.width/2, e.y + e.height/2
                    ex = Explosion(cx, cy)
                    self.explosions.append(ex)
                    self.add_widget(ex)
                    # remove bullet
                    if b in self.bullets:
                        self.bullets.remove(b)
                        if b.parent: self.remove_widget(b)
                    # damage enemy
                    e.health -= 1
                    if e.health <= 0:
                        if e in self.enemies: self.enemies.remove(e)
                        if e.parent: self.remove_widget(e)
                        self.score += getattr(e, 'points', 10)
                        self.score_lbl.text = f"Score: {self.score}"
                    break
        # explosions fallback anim
        for ex in self.explosions[:]:
            if hasattr(ex, 'update'):
                ex.update(dt)
            if not ex.parent and ex in self.explosions:
                self.explosions.remove(ex)
        # player touch-collision with enemy: we will remove enemy but NOT reduce health (per request)
        for e in self.enemies[:]:
            if self.aabb(self.player, e):
                cx, cy = e.x + e.width/2, e.y + e.height/2
                ex = Explosion(cx, cy); self.explosions.append(ex); self.add_widget(ex)
                if e in self.enemies: self.enemies.remove(e)
                if e.parent: self.remove_widget(e)
        # keep overlay sized
        self.pause_rect.size = (Window.width, Window.height)

    def enemy_fire(self, enemy):
        # Aim slightly toward player Y with caps
        vy = 0
        if random.random() < 0.85:
            delta = (self.player.center_y - enemy.center_y)
            vy = clamp(delta * 0.02, -C['ENEMY_BULLET_SPEED']*0.4, C['ENEMY_BULLET_SPEED']*0.4)
        # try image for enemy bullets if exists
        img_path = os.path.join(os.path.dirname(__file__), 'defender','images','enemy_bullet.png')
        eb = EnemyBullet(enemy.x - C['ENEMY_BULLET_W'], enemy.center_y - C['ENEMY_BULLET_H']/2, vy=vy,
                         img_path=img_path, speed=max(4, int(C['ENEMY_BULLET_SPEED'])))
        self.enemy_bullets.append(eb)
        self.add_widget(eb)

    def damage_player(self, amount):
        # only enemy bullets reduce health (we call this only from enemy bullet hit)
        self.health = clamp(self.health - amount, 0, self.max_health)
        self.draw_health_bar()
        if self.health <= 0:
            self.game_over()

    def game_over(self):
        self.paused = True
        self.pause_overlay.opacity = 1
        self.pause_label.text = f'GAME OVER\nScore: {self.score}\nTap ⏻ to restart'
        self.pause_btn.text = '⏻'
        self.pause_btn.unbind(on_release=self.toggle_pause)
        self.pause_btn.bind(on_release=self.restart)

    def restart(self, *_):
        for coll in (self.bullets, self.enemy_bullets, self.enemies, self.explosions):
            for w in coll[:]:
                if w.parent: self.remove_widget(w)
                if w in coll: coll.remove(w)
        self.score = 0
        self.score_lbl.text = f"Score: {self.score}"
        self.health = self.max_health
        self.draw_health_bar()
        self.player.pos = (C['MARGIN'] * 3, (C['CENTER_Y'] + C['TOP_Y']) / 2 - self.player.height / 2)
        self.pause_overlay.opacity = 0
        self.paused = False
        self.pause_btn.text = '⏸'
        self.pause_btn.unbind(on_release=self.restart)
        self.pause_btn.bind(on_release=self.toggle_pause)

    @staticmethod
    def aabb(a, b):
        ax, ay = a.pos; aw, ah = a.size
        bx, by = b.pos; bw, bh = b.size
        return (ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by)

    def on_window_resize(self, *_):
        global C
        C = R()
        self.player.rescale()
        self.score_lbl.font_size = C['HUD_FONT']
        self.pause_label.font_size = C['PAUSE_FONT']
        self.draw_health_bar()
        top_frac = C['TOP_Y'] / float(Window.height)
        self.audio_btn.pos_hint = {'x':0.02,'y':top_frac + 0.01}
        self.pause_btn.pos_hint = {'x':0.90,'y':top_frac + 0.01}

# ---------------- App ----------------
class DefenderApp(App):
    def build(self):
        return Game()

if __name__ == '__main__':
    DefenderApp().run()