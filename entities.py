"""All game objects: Player, Block, Spike, Portal, Orb."""

import pygame
import math
import colorsys
import random
from constants import *
from particles import ParticleSystem, Particle


# ─── Trail ────────────────────────────────────────────────────────────────────

class TrailPoint:
    __slots__ = ("x", "y", "angle", "form", "alpha")

    def __init__(self, x, y, angle, form):
        self.x = x
        self.y = y
        self.angle = angle
        self.form = form
        self.alpha = 180

    def fade(self):
        self.alpha = max(0, self.alpha - 18)


# ─── Player ───────────────────────────────────────────────────────────────────

class Player:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x = float(PLAYER_SPAWN_X)
        self.y = float(GROUND_TOP - PLAYER_H)
        self.vy = 0.0
        self.on_ground = False
        self.jump_count = 0
        self.form = CUBE
        self.gravity_dir = 1          # +1 normal, -1 flipped
        self.angle = 0.0
        self.alive = True
        self.hue = 180.0
        self.invincible = 0           # frames
        self.trail: list[TrailPoint] = []
        self._trail_timer = 0
        self.particles = ParticleSystem()
        self._near_miss_cooldown = 0

    # ── Geometry ──────────────────────────────────────────────────────────────

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.y), PLAYER_W, PLAYER_H)

    def get_color(self, hue_offset=0.0):
        h = ((self.hue + hue_offset) % 360) / 360.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.80, 1.0)
        return (int(r * 255), int(g * 255), int(b * 255))

    # ── Input ─────────────────────────────────────────────────────────────────

    def handle_input(self, keys, events):
        if not self.alive:
            return
        jump = any(
            e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w)
            or e.type == pygame.MOUSEBUTTONDOWN
            for e in events
        )
        held = (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
                or pygame.mouse.get_pressed()[0])

        if self.form == CUBE:
            if jump:
                self._cube_jump()
        elif self.form == WAVE:
            self.vy = -WAVE_SPEED if held else WAVE_SPEED
        elif self.form == BALL:
            if jump:
                self.gravity_dir *= -1
                self.vy = BALL_FLIP_VEL * self.gravity_dir

    def _cube_jump(self):
        if self.jump_count < 2:
            self.vy = JUMP_VEL if self.jump_count == 0 else DOUBLE_JUMP_VEL
            self.jump_count += 1

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self, scroll, tiles, spikes, portals, orbs, near_miss_cb=None):
        if not self.alive:
            self.particles.update()
            return

        # Physics
        if self.form != WAVE:
            self.vy += GRAVITY * self.gravity_dir
            self.vy = max(-TERMINAL_VEL, min(TERMINAL_VEL, self.vy))
        self.y += self.vy

        # Tile collisions (vertical only — horizontal = death)
        self.on_ground = False
        prect = self.get_rect()
        for tile in tiles:
            trect = tile.get_rect()
            if not prect.colliderect(trect):
                continue
            ov_x = min(prect.right - trect.left, trect.right - prect.left)
            ov_y = min(prect.bottom - trect.top,  trect.bottom - prect.top)
            if ov_y <= ov_x:
                # Vertical resolution
                if prect.centery < trect.centery:
                    self.y = trect.top - PLAYER_H
                    self.vy = 0
                    if self.gravity_dir == 1:
                        self.on_ground = True
                        self.jump_count = 0
                else:
                    self.y = trect.bottom
                    self.vy = 0
                    if self.gravity_dir == -1:
                        self.on_ground = True
                        self.jump_count = 0
            else:
                # Horizontal = death
                if self.invincible <= 0:
                    self._die()
                    return

        # Hard floor / ceiling  (floor = top of ground strip)
        floor_y = float(GROUND_TOP - PLAYER_H)   # player top when resting on ground
        if self.gravity_dir == 1:
            if self.y >= floor_y:
                self.y = floor_y
                self.vy = 0
                self.on_ground = True
                self.jump_count = 0
            if self.y <= 0:
                self.y = 0.0
                self.vy = 0
        else:
            if self.y <= 0:
                self.y = 0.0
                self.vy = 0
                self.on_ground = True
                self.jump_count = 0
            if self.y >= floor_y:
                self.y = floor_y
                self.vy = 0

        # Spike collision
        if self.invincible <= 0:
            prect = self.get_rect()
            for spike in spikes:
                if prect.colliderect(spike.get_hitbox()):
                    self._die()
                    return

        # Near-miss detection (after boundary checks)
        if self.invincible <= 0 and self._near_miss_cooldown <= 0 and near_miss_cb:
            prect = self.get_rect()
            expanded = prect.inflate(18, 18)
            for spike in spikes:
                if expanded.colliderect(spike.get_hitbox()):
                    near_miss_cb()
                    self._near_miss_cooldown = 45
                    break

        # Portal collision
        prect = self.get_rect()
        for portal in portals:
            if not portal.used and prect.colliderect(portal.get_rect()):
                portal.used = True
                self.form = portal.form
                self.gravity_dir = 1
                self.vy = 0
                if self.form == CUBE:
                    self.jump_count = 0
                self.particles.explode(
                    self.x + PLAYER_W // 2, self.y + PLAYER_H // 2,
                    PORTAL_COLORS[portal.form], 28
                )

        # Orb collection
        for orb in orbs:
            if not orb.collected and prect.colliderect(orb.get_rect()):
                orb.collected = True
                self.invincible = 110
                self.particles.explode(
                    self.x + PLAYER_W // 2, self.y + PLAYER_H // 2,
                    C_YELLOW, 22
                )

        # Rotation
        if self.form == CUBE:
            self.angle = (self.angle + (scroll * 3 if not self.on_ground else 0)) % 360
            if self.on_ground:
                target = round(self.angle / 90) * 90
                self.angle += (target - self.angle) * 0.25
        elif self.form == WAVE:
            self.angle = math.degrees(math.atan2(self.vy, scroll))
        elif self.form == BALL:
            self.angle = (self.angle + scroll * 4 * self.gravity_dir) % 360

        # Hue drift
        self.hue = (self.hue + 0.35) % 360

        if self.invincible > 0:
            self.invincible -= 1
        if self._near_miss_cooldown > 0:
            self._near_miss_cooldown -= 1

        # Trail
        self._trail_timer += 1
        if self._trail_timer >= TRAIL_STEP:
            self._trail_timer = 0
            cx = self.x + PLAYER_W / 2
            cy = self.y + PLAYER_H / 2
            self.trail.append(TrailPoint(cx, cy, self.angle, self.form))
            if len(self.trail) > TRAIL_MAX:
                self.trail.pop(0)
        for tp in self.trail:
            tp.fade()
        self.trail = [tp for tp in self.trail if tp.alpha > 0]

        # Foot particles
        if random.random() < 0.25:
            color = self.get_color()
            self.particles.emit(
                self.x + PLAYER_W / 2, self.y + PLAYER_H,
                color, count=1, vx_r=(-1.0, 1.0), vy_r=(0.5, 2.5), life_r=(8, 18), size_r=(1, 3)
            )
        self.particles.update()

    def _die(self):
        self.alive = False
        cx = self.x + PLAYER_W / 2
        cy = self.y + PLAYER_H / 2
        for _ in range(50):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(1.5, 9.0)
            color = self.get_color(random.uniform(-30, 60))
            self.particles._pool.append(Particle(
                cx, cy, color,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                random.randint(30, 65),
                random.randint(3, 9),
            ))

    # ── Draw ──────────────────────────────────────────────────────────────────

    def draw(self, surface: pygame.Surface):
        # Trail
        for i, tp in enumerate(reversed(self.trail)):
            h = ((self.hue - i * 6) % 360) / 360.0
            r2, g2, b2 = colorsys.hsv_to_rgb(h, 0.7, 0.9)
            col = (int(r2 * 255), int(g2 * 255), int(b2 * 255))
            sz = max(3, (PLAYER_W // 2) - i * 2)
            s = pygame.Surface((sz * 2, sz * 2), pygame.SRCALPHA)
            if tp.form == CUBE:
                pygame.draw.rect(s, (*col, tp.alpha),
                                 (0, 0, sz * 2, sz * 2), border_radius=3)
            elif tp.form == WAVE:
                pts = [(sz, 0), (sz*2, sz), (sz, sz*2), (0, sz)]
                pygame.draw.polygon(s, (*col, tp.alpha), pts)
            else:
                pygame.draw.circle(s, (*col, tp.alpha), (sz, sz), sz)
            surface.blit(s, (int(tp.x) - sz, int(tp.y) - sz))

        self.particles.draw(surface)

        if not self.alive:
            return
        if self.invincible > 0 and (self.invincible // 4) % 2 == 0:
            return

        color = self.get_color()
        cx = int(self.x + PLAYER_W / 2)
        cy = int(self.y + PLAYER_H / 2)
        bright = tuple(min(255, c + 90) for c in color)

        if self.form == CUBE:
            surf = pygame.Surface((PLAYER_W + 12, PLAYER_H + 12), pygame.SRCALPHA)
            # Glow layers
            for g in (10, 6, 2):
                pygame.draw.rect(surf, (*color, 20),
                    (6 - g, 6 - g, PLAYER_W + g*2, PLAYER_H + g*2), border_radius=5)
            pygame.draw.rect(surf, (*color, 235),
                             (6, 6, PLAYER_W, PLAYER_H), border_radius=4)
            pygame.draw.rect(surf, (*bright, 200),
                             (11, 11, PLAYER_W - 10, PLAYER_H - 10), border_radius=2)
            rotated = pygame.transform.rotate(surf, -self.angle)
            surface.blit(rotated, rotated.get_rect(center=(cx, cy)))

        elif self.form == WAVE:
            # Diamond
            pts = [(cx, cy - PLAYER_H//2), (cx + PLAYER_W//2, cy),
                   (cx, cy + PLAYER_H//2), (cx - PLAYER_W//2, cy)]
            gs = pygame.Surface((PLAYER_W + 24, PLAYER_H + 24), pygame.SRCALPHA)
            gpts = [(PLAYER_W//2+12, 4), (PLAYER_W+20, PLAYER_H//2+12),
                    (PLAYER_W//2+12, PLAYER_H+20), (4, PLAYER_H//2+12)]
            pygame.draw.polygon(gs, (*color, 35), gpts)
            surface.blit(gs, (cx - PLAYER_W//2 - 12, cy - PLAYER_H//2 - 12))
            pygame.draw.polygon(surface, color, pts)
            ipts = [(cx, cy - PLAYER_H//4), (cx + PLAYER_W//4, cy),
                    (cx, cy + PLAYER_H//4), (cx - PLAYER_W//4, cy)]
            pygame.draw.polygon(surface, bright, ipts)

        elif self.form == BALL:
            r = PLAYER_W // 2
            for gr in range(r + 12, r - 1, -4):
                gs = pygame.Surface((gr*2, gr*2), pygame.SRCALPHA)
                pygame.draw.circle(gs, (*color, 18), (gr, gr), gr)
                surface.blit(gs, (cx - gr, cy - gr))
            pygame.draw.circle(surface, color, (cx, cy), r)
            pygame.draw.circle(surface, bright, (cx, cy), r // 2)
            ar = math.radians(self.angle)
            ix = cx + int(math.cos(ar) * r * 0.65)
            iy = cy + int(math.sin(ar) * r * 0.65)
            pygame.draw.circle(surface, C_WHITE, (ix, iy), 4)


# ─── Static Obstacles / Objects ───────────────────────────────────────────────

class Block:
    def __init__(self, x, y, w=TILE, h=TILE):
        self.x = x
        self.y = y
        self.w = w
        self.h = h

    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.w, self.h)

    def draw(self, surface):
        r = self.get_rect()
        pygame.draw.rect(surface, C_BLOCK, r, border_radius=3)
        pygame.draw.rect(surface, C_BLOCK_HI, r, width=2, border_radius=3)
        # Inner diamond decoration
        cx, cy = r.centerx, r.centery
        s = min(self.w, self.h) // 4
        pts = [(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)]
        pygame.draw.polygon(surface, C_BLOCK_HI, pts)


class Spike:
    """Upward-pointing spike. flip=True → downward (from ceiling)."""

    def __init__(self, x, y, flip=False):
        self.x = x
        self.y = y
        self.flip = flip

    def get_hitbox(self):
        # Slightly smaller than visual for forgiveness
        margin = 5
        return pygame.Rect(self.x + margin, self.y + margin,
                           TILE - margin * 2, TILE - margin * 2)

    def draw(self, surface):
        if not self.flip:
            pts = [
                (self.x + TILE // 2, self.y),
                (self.x + TILE, self.y + TILE),
                (self.x, self.y + TILE),
            ]
        else:
            pts = [
                (self.x + TILE // 2, self.y + TILE),
                (self.x + TILE, self.y),
                (self.x, self.y),
            ]
        pygame.draw.polygon(surface, C_SPIKE, pts)
        pygame.draw.polygon(surface, C_SPIKE_HI, pts, width=2)


class Portal:
    W, H = 30, TILE * 3

    def __init__(self, x, y, form):
        self.x = x
        self.y = y
        self.form = form
        self.used = False
        self._anim = 0

    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.W, self.H)

    def update(self):
        self._anim = (self._anim + 3) % 360

    def draw(self, surface):
        color = PORTAL_COLORS[self.form]
        r = self.get_rect()
        # Glow
        for expand in (16, 10, 4):
            gs = pygame.Surface((r.w + expand*2, r.h + expand*2), pygame.SRCALPHA)
            pygame.draw.rect(gs, (*color, 20),
                             (0, 0, r.w + expand*2, r.h + expand*2), border_radius=8)
            surface.blit(gs, (r.x - expand, r.y - expand))
        pygame.draw.rect(surface, color, r, border_radius=6)
        # Animated inner symbol
        cx, cy = r.centerx, r.centery
        ar = math.radians(self._anim)
        symbol_r = 10
        for i in range(6):
            a = ar + i * math.tau / 6
            px = cx + int(math.cos(a) * symbol_r)
            py = cy + int(math.sin(a) * symbol_r)
            pygame.draw.circle(surface, C_WHITE, (px, py), 3)
        # Label
        font = pygame.font.SysFont("monospace", 11, bold=True)
        label = {"cube": "■", "wave": "◆", "ball": "●"}[self.form]
        txt = font.render(label, True, C_WHITE)
        surface.blit(txt, txt.get_rect(center=(cx, cy)))


class Orb:
    R = 12

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False
        self._anim = 0

    def get_rect(self):
        return pygame.Rect(self.x - self.R, self.y - self.R, self.R * 2, self.R * 2)

    def update(self):
        self._anim = (self._anim + 2) % 360

    def draw(self, surface):
        if self.collected:
            return
        color = C_YELLOW
        ar = math.radians(self._anim)
        cx, cy = self.x, self.y
        # Outer glow
        for gr in (self.R + 8, self.R + 4, self.R):
            gs = pygame.Surface((gr*2, gr*2), pygame.SRCALPHA)
            pygame.draw.circle(gs, (*color, 22), (gr, gr), gr)
            surface.blit(gs, (cx - gr, cy - gr))
        pygame.draw.circle(surface, color, (cx, cy), self.R)
        pygame.draw.circle(surface, C_WHITE, (cx, cy), self.R // 2)
        # Orbiting dot
        dx = cx + int(math.cos(ar) * (self.R + 5))
        dy = cy + int(math.sin(ar) * (self.R + 5))
        pygame.draw.circle(surface, C_WHITE, (dx, dy), 3)
