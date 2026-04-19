"""Main game class: states, loop, rendering."""

import pygame
import math
import colorsys
import random
from constants import *
from entities import Player
from level import Level
from particles import ParticleSystem


# ─── States ───────────────────────────────────────────────────────────────────
MENU   = "menu"
PLAY   = "play"
DEAD   = "dead"
WIN    = "win"   # unused, but ready


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self._fonts_init()
        self._state = MENU
        self._frame = 0
        self._hue_bg = 220.0          # shifting background hue

        # Menu particles
        self._menu_particles = ParticleSystem()

        self._new_game()

    # ── Init ──────────────────────────────────────────────────────────────────

    def _fonts_init(self):
        self._font_big   = pygame.font.SysFont("monospace", 52, bold=True)
        self._font_med   = pygame.font.SysFont("monospace", 28, bold=True)
        self._font_small = pygame.font.SysFont("monospace", 18)
        self._font_tiny  = pygame.font.SysFont("monospace", 13)

    def _new_game(self):
        self._player = Player()
        self._level  = Level()
        self._scroll = BASE_SCROLL
        self._score  = 0
        self._combo  = 0
        self._combo_timer = 0
        self._near_misses = 0
        self._best   = getattr(self, "_best", 0)
        self._death_frame = 0
        self._beat_frame = 0
        self._beat_pulse = 0.0
        self._near_miss_popups: list[dict] = []  # [{text, x, y, life}]

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self):
        while True:
            events = pygame.event.get()
            keys   = pygame.key.get_pressed()
            for e in events:
                if e.type == pygame.QUIT:
                    return

            self._frame += 1
            self._hue_bg = (self._hue_bg + 0.04) % 360

            if self._state == MENU:
                self._update_menu(events, keys)
                self._draw_menu()
            elif self._state == PLAY:
                self._update_play(events, keys)
                self._draw_play()
            elif self._state == DEAD:
                self._update_dead(events, keys)
                self._draw_dead()

            pygame.display.flip()
            self.clock.tick(FPS)

    # ── Menu ──────────────────────────────────────────────────────────────────

    def _update_menu(self, events, keys):
        self._menu_particles.update()
        if random.random() < 0.15:
            h = random.uniform(0, 360)
            r2, g2, b2 = colorsys.hsv_to_rgb(h / 360, 0.8, 1.0)
            col = (int(r2*255), int(g2*255), int(b2*255))
            self._menu_particles.emit(
                random.randint(0, WIDTH), HEIGHT,
                col, count=1, vx_r=(-1, 1), vy_r=(-3, -1), life_r=(40, 80)
            )
        for e in events:
            if (e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_RETURN,
                                                       pygame.K_UP, pygame.K_w)
                    or e.type == pygame.MOUSEBUTTONDOWN):
                self._state = PLAY

    def _draw_menu(self):
        self._draw_bg()
        self._menu_particles.draw(self.screen)

        # Title
        title_color = self._hue_color(self._hue_bg, s=0.8)
        shadow = self._font_big.render(TITLE, True, (10, 10, 20))
        self.screen.blit(shadow, shadow.get_rect(center=(WIDTH//2 + 3, HEIGHT//2 - 80 + 3)))
        txt = self._font_big.render(TITLE, True, title_color)
        self.screen.blit(txt, txt.get_rect(center=(WIDTH//2, HEIGHT//2 - 80)))

        sub = self._font_small.render("Un Geometry Dash réinventé", True, C_WHITE)
        self.screen.blit(sub, sub.get_rect(center=(WIDTH//2, HEIGHT//2 - 20)))

        pulse = 0.85 + 0.15 * math.sin(self._frame * 0.08)
        prompt_col = tuple(int(c * pulse) for c in C_CYAN)
        p = self._font_med.render("[ ESPACE / CLIC ] pour démarrer", True, prompt_col)
        self.screen.blit(p, p.get_rect(center=(WIDTH//2, HEIGHT//2 + 50)))

        # Controls hint
        controls = [
            "■  CUBE  — Espace : sauter (double saut)",
            "◆  WAVE  — Maintenu : monter / relâcher : descendre",
            "●  BALL  — Espace : inverser la gravité",
            "★  ORB   — Ramasser pour l'invincibilité",
        ]
        for i, line in enumerate(controls):
            col = self._hue_color((self._hue_bg + i * 30) % 360, s=0.6, v=0.8)
            t = self._font_tiny.render(line, True, col)
            self.screen.blit(t, (WIDTH//2 - 220, HEIGHT//2 + 110 + i * 18))

        if self._best > 0:
            best_txt = self._font_small.render(f"Meilleur : {self._best}", True, C_YELLOW)
            self.screen.blit(best_txt, best_txt.get_rect(center=(WIDTH//2, HEIGHT - 50)))

    # ── Play ──────────────────────────────────────────────────────────────────

    def _update_play(self, events, keys):
        # Beat pulse
        self._beat_frame += 1
        if self._beat_frame >= BEAT_INTERVAL:
            self._beat_frame = 0
            self._beat_pulse = 1.0
        self._beat_pulse = max(0.0, self._beat_pulse - 0.07)

        # Scroll speed creep
        self._scroll = min(MAX_SCROLL, self._scroll + SCROLL_ACCEL)

        # Input → player
        self._player.handle_input(keys, events)

        # Level update
        self._level.update(self._scroll)
        self._level.update_animations()

        # Portal/orb sync (mark originals used/collected)
        s_portals = self._level.get_portals_screen()
        s_orbs    = self._level.get_orbs_screen()

        def near_miss_cb():
            self._near_misses += 1
            self._combo += 1
            self._combo_timer = 90
            popup = {
                "text": f"+NEAR MISS  x{self._combo}",
                "x": self._player.x + PLAYER_W + 10,
                "y": self._player.y - 10,
                "life": 55,
                "max_life": 55,
            }
            self._near_miss_popups.append(popup)

        self._player.update(
            self._scroll,
            self._level.get_blocks_screen(),
            self._level.get_spikes_screen(),
            s_portals,
            s_orbs,
            near_miss_cb,
        )

        # Sync portal used flags back
        for sp in s_portals:
            if sp.used and hasattr(sp, "_portal_ref"):
                sp._portal_ref.used = True
        for so in s_orbs:
            if so.collected and hasattr(so, "_orb_ref"):
                so._orb_ref.collected = True

        # Score
        if self._player.alive:
            self._score += 1

        # Combo decay
        if self._combo_timer > 0:
            self._combo_timer -= 1
        else:
            self._combo = 0

        # Near-miss popups
        for popup in self._near_miss_popups:
            popup["life"] -= 1
            popup["y"] -= 0.7
        self._near_miss_popups = [p for p in self._near_miss_popups if p["life"] > 0]

        # Death?
        if not self._player.alive:
            self._death_frame = 0
            if self._score > self._best:
                self._best = self._score
            self._state = DEAD

    def _draw_play(self):
        self._draw_bg()
        self._draw_grid()
        self._level.draw(self.screen)
        self._player.draw(self.screen)
        self._draw_hud()

        # Near-miss popups
        for popup in self._near_miss_popups:
            alpha = int(255 * popup["life"] / popup["max_life"])
            col = (*C_YELLOW, alpha)
            surf = pygame.Surface((220, 24), pygame.SRCALPHA)
            t = self._font_tiny.render(popup["text"], True, (*C_YELLOW, alpha))
            surf.blit(t, (0, 0))
            self.screen.blit(surf, (int(popup["x"]), int(popup["y"])))

    def _draw_hud(self):
        # Score
        score_txt = self._font_med.render(f"{self._score}", True, C_WHITE)
        self.screen.blit(score_txt, (WIDTH - score_txt.get_width() - 20, 16))

        # Form indicator
        form_symbols = {CUBE: "■", WAVE: "◆", BALL: "●"}
        form_colors  = {CUBE: C_CYAN, WAVE: C_ORANGE, BALL: C_GREEN}
        sym = form_symbols[self._player.form]
        col = form_colors[self._player.form]
        ft = self._font_med.render(sym + " " + self._player.form.upper(), True, col)
        self.screen.blit(ft, (20, 16))

        # Combo
        if self._combo > 1:
            pulse = 1.0 + 0.2 * math.sin(self._frame * 0.3)
            c_txt = self._font_small.render(f"COMBO ×{self._combo}", True, C_YELLOW)
            scaled = pygame.transform.scale(
                c_txt, (int(c_txt.get_width() * pulse), int(c_txt.get_height() * pulse))
            )
            self.screen.blit(scaled, (20, 48))

        # Invincibility bar
        if self._player.invincible > 0:
            bar_w = int(150 * self._player.invincible / 110)
            pygame.draw.rect(self.screen, C_YELLOW,
                             (20, HEIGHT - 30, bar_w, 8), border_radius=4)
            txt = self._font_tiny.render("SHIELD", True, C_YELLOW)
            self.screen.blit(txt, (20 + bar_w + 6, HEIGHT - 32))

        # Speed indicator (small)
        speed_pct = (self._scroll - BASE_SCROLL) / (MAX_SCROLL - BASE_SCROLL)
        spd_txt = self._font_tiny.render(
            f"×{self._scroll:.1f}", True,
            self._hue_color((120 - speed_pct * 120) % 360)
        )
        self.screen.blit(spd_txt, (WIDTH - spd_txt.get_width() - 20, 50))

    # ── Dead ──────────────────────────────────────────────────────────────────

    def _update_dead(self, events, keys):
        self._death_frame += 1
        self._player.particles.update()
        for e in events:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                self._new_game()
                self._state = PLAY
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                self._new_game()
                self._state = MENU
            if e.type == pygame.MOUSEBUTTONDOWN and self._death_frame > 60:
                self._new_game()
                self._state = PLAY

    def _draw_dead(self):
        self._draw_bg()
        self._level.draw(self.screen)
        self._player.draw(self.screen)

        # Darkening overlay fades in
        alpha = min(160, self._death_frame * 3)
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        self.screen.blit(overlay, (0, 0))

        if self._death_frame > 20:
            dy = max(0, 40 - (self._death_frame - 20) * 2)
            cx = WIDTH // 2

            dead_col = self._hue_color(self._hue_bg, s=0.8)
            dead_txt = self._font_big.render("MORT", True, dead_col)
            self.screen.blit(dead_txt, dead_txt.get_rect(center=(cx, 180 + dy)))

            sc_txt = self._font_med.render(f"Score : {self._score}", True, C_WHITE)
            self.screen.blit(sc_txt, sc_txt.get_rect(center=(cx, 260 + dy)))

            nm_txt = self._font_small.render(
                f"Near-miss : {self._near_misses}", True, C_YELLOW)
            self.screen.blit(nm_txt, nm_txt.get_rect(center=(cx, 300 + dy)))

            if self._score >= self._best:
                best_txt = self._font_med.render("★ NOUVEAU RECORD ★", True, C_YELLOW)
                pulse = 1.0 + 0.12 * math.sin(self._death_frame * 0.15)
                scaled = pygame.transform.scale(
                    best_txt,
                    (int(best_txt.get_width() * pulse), int(best_txt.get_height() * pulse))
                )
                self.screen.blit(scaled, scaled.get_rect(center=(cx, 350 + dy)))
            else:
                best_txt = self._font_small.render(
                    f"Meilleur : {self._best}", True, C_CYAN)
                self.screen.blit(best_txt, best_txt.get_rect(center=(cx, 350 + dy)))

        if self._death_frame > 60:
            blink = (self._death_frame // 20) % 2 == 0
            if blink:
                r_txt = self._font_med.render("[R] Rejouer   [Échap] Menu", True, C_WHITE)
                self.screen.blit(r_txt, r_txt.get_rect(center=(WIDTH//2, 430)))

    # ── Background ────────────────────────────────────────────────────────────

    def _draw_bg(self):
        self.screen.fill(C_BG)
        self._draw_stars()

    def _draw_stars(self):
        """Pseudo-static star field seeded by position."""
        rng = random.Random(42)
        for _ in range(80):
            sx = rng.randint(0, WIDTH)
            sy = rng.randint(0, GROUND_TOP - 10)
            br = rng.randint(60, 160)
            pygame.draw.circle(self.screen, (br, br, br + 20), (sx, sy), 1)

    def _draw_grid(self):
        """Beat-pulsing background grid."""
        pulse = self._beat_pulse
        base_alpha = 12
        pulse_alpha = int(base_alpha + pulse * 20)
        grid_color = (*self._hue_color(self._hue_bg, s=0.6, v=0.4), pulse_alpha)

        grid_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        offset_x = int(self._level.scroll_x) % TILE
        for gx in range(-TILE, WIDTH + TILE, TILE):
            pygame.draw.line(grid_surf, grid_color, (gx - offset_x, 0), (gx - offset_x, HEIGHT))
        for gy in range(0, GROUND_TOP, TILE):
            pygame.draw.line(grid_surf, grid_color, (0, gy), (WIDTH, gy))
        self.screen.blit(grid_surf, (0, 0))

    # ── Utility ───────────────────────────────────────────────────────────────

    def _hue_color(self, hue, s=0.85, v=1.0):
        r, g, b = colorsys.hsv_to_rgb(hue / 360, s, v)
        return (int(r * 255), int(g * 255), int(b * 255))
