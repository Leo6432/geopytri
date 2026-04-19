"""Procedural level generation using hand-crafted chunk templates."""

import random
from constants import *
from entities import Block, Spike, Portal, Orb


# ─── Chunk helpers ────────────────────────────────────────────────────────────

def _block(col, row):   return ("block",  col, row)
def _spike(col, row):   return ("spike",  col, row)
def _spikef(col, row):  return ("spikef", col, row)  # flip (ceiling)
def _portal(col, form): return ("portal", col, form)
def _orb(col, row):     return ("orb",    col, row)


# row 0 = one tile above ground (on top of ground surface)
# col = tile column from chunk left edge

CUBE_EASY = [
    # simple gap
    [_spike(2, 0)],
    [_spike(3, 0)],
    [_block(2, 0), _spike(4, 0)],
    [_spike(2, 0), _spike(3, 0)],
    [_spike(5, 0)],
    [],  # empty (breather)
]

CUBE_MEDIUM = [
    [_block(2, 0), _block(2, 1), _spike(4, 0)],
    [_spike(2, 0), _spike(3, 0), _spike(4, 0)],
    [_block(2, 0), _spike(5, 0), _spike(6, 0)],
    [_block(3, 0), _block(4, 0), _spike(6, 0)],
    [_spike(2, 0), _block(4, 0), _spike(7, 0)],
    [_block(2, 0), _block(2, 1), _block(2, 2), _spike(4, 0)],
    [_spike(2, 0), _orb(5 * TILE + PLAYER_SPAWN_X, 3)],  # col encoded as pixel for orb
]

CUBE_HARD = [
    [_block(1, 0), _spike(3, 0), _spike(4, 0), _block(6, 0)],
    [_spike(1, 0), _spike(2, 0), _block(4, 0), _spike(6, 0)],
    [_block(1, 0), _block(1, 1), _block(3, 0), _block(3, 1), _spike(5, 0)],
    [_spike(1, 0), _block(3, 0), _block(3, 1), _block(3, 2), _spike(5, 0)],
]

WAVE_CHUNKS = [
    # (ceil_col, floor_col, gap_tiles)   — simplified passage
    # We encode as list of spike rows for ceiling/floor
    # Format: spikef at row -N from ceiling (row measured from ceiling down in tiles)
    # Actually encode wave chunks as (obstacle_type, col, y_pixel_offset_from_center)
    [],  # open passage
    [],
    [],  # Keep wave sections mostly open, obstacles via spikes on floor/ceiling
]

BALL_CHUNKS = [
    [_spike(2, 0), _spikef(4, 0)],
    [_spike(1, 0), _spike(2, 0), _spikef(3, 0), _spikef(4, 0)],
    [_spikef(2, 0), _spike(4, 0)],
    [_spike(3, 0), _spikef(5, 0), _spike(7, 0)],
    [],
]


class Level:
    CHUNK_W = 10   # tiles per chunk

    def __init__(self):
        self.scroll_x = 0.0
        self.blocks: list[Block] = []
        self.spikes: list[Spike] = []
        self.portals: list[Portal] = []
        self.orbs: list[Orb] = []
        self._gen_x = 0         # world x where next chunk will be placed
        self._form_section = CUBE
        self._section_counter = 0
        self._section_length = 0
        self._difficulty = 0.0  # 0..1
        self._build_initial()

    # ── Public ────────────────────────────────────────────────────────────────

    def update(self, scroll_speed: float):
        self.scroll_x += scroll_speed
        # Generate ahead
        while self._gen_x - self.scroll_x < WIDTH * 2.5:
            self._generate_chunk()
        # Cull off-screen objects
        cutoff = self.scroll_x - TILE * 2
        self.blocks = [b for b in self.blocks if b.x - self.scroll_x > -TILE * 3]
        self.spikes = [s for s in self.spikes if s.x - self.scroll_x > -TILE * 3]
        self.portals = [p for p in self.portals if p.x - self.scroll_x > -TILE * 3]
        self.orbs    = [o for o in self.orbs    if o.x - self.scroll_x > -TILE * 3]

    def get_visible_objects(self):
        """Return objects shifted by scroll for drawing."""
        return self.blocks, self.spikes, self.portals, self.orbs

    def screen_x(self, world_x):
        return world_x - self.scroll_x

    def draw(self, surface: "pygame.Surface"):
        # Ground strip
        import pygame
        ground_rect = pygame.Rect(0, GROUND_TOP, WIDTH, HEIGHT - GROUND_TOP)
        pygame.draw.rect(surface, C_GROUND, ground_rect)
        # Ground edge line
        pygame.draw.line(surface, C_BLOCK_HI, (0, GROUND_TOP), (WIDTH, GROUND_TOP), 2)

        sx = self.scroll_x
        for b in self.blocks:
            b_shifted = Block(int(b.x - sx), b.y, b.w, b.h)
            b_shifted.draw(surface)
        for s in self.spikes:
            s_shifted = Spike(int(s.x - sx), s.y, s.flip)
            s_shifted.draw(surface)
        for p in self.portals:
            p._draw_at(surface, int(p.x - sx))
        for o in self.orbs:
            o._draw_at(surface, int(o.x - sx))

    def update_animations(self):
        for p in self.portals:
            p.update()
        for o in self.orbs:
            o.update()

    # ── Collision helpers (uses world coords, but player uses screen coords) ──

    def get_blocks_screen(self):
        sx = self.scroll_x
        return [Block(int(b.x - sx), b.y, b.w, b.h) for b in self.blocks]

    def get_spikes_screen(self):
        sx = self.scroll_x
        return [Spike(int(s.x - sx), s.y, s.flip) for s in self.spikes]

    def get_portals_screen(self):
        sx = self.scroll_x
        result = []
        for p in self.portals:
            np = Portal(int(p.x - sx), p.y, p.form)
            np.used = p.used
            np._portal_ref = p
            result.append(np)
        return result

    def get_orbs_screen(self):
        sx = self.scroll_x
        result = []
        for o in self.orbs:
            no = Orb(int(o.x - sx), o.y)
            no.collected = o.collected
            no._orb_ref = o
            result.append(no)
        return result

    # ── Generation ────────────────────────────────────────────────────────────

    def _build_initial(self):
        """Generate a safe starting runway."""
        start_x = WIDTH + TILE * 2
        # Flat ground — just tiles below
        self._gen_x = start_x
        # Safe runway: 6 empty chunks
        for _ in range(6):
            self._place_ground_row()
            self._gen_x += self.CHUNK_W * TILE

    def _place_ground_row(self):
        """Nothing — ground is drawn as a strip, not individual tiles."""
        pass

    def _generate_chunk(self):
        self._difficulty = min(1.0, self._difficulty + 0.008)
        self._section_counter += 1

        # Decide section transitions
        if self._section_counter >= self._section_length:
            self._new_section()

        x0 = self._gen_x

        if self._form_section == CUBE:
            self._gen_cube_chunk(x0)
        elif self._form_section == WAVE:
            self._gen_wave_chunk(x0)
        elif self._form_section == BALL:
            self._gen_ball_chunk(x0)

        self._gen_x += self.CHUNK_W * TILE

    def _new_section(self):
        self._section_counter = 0
        if self._difficulty < 0.3:
            # Stay cube
            self._form_section = CUBE
            self._section_length = random.randint(8, 14)
        else:
            forms = [CUBE, CUBE, WAVE, BALL] if self._difficulty < 0.6 else [CUBE, WAVE, BALL]
            new_form = random.choice(forms)
            if new_form != self._form_section:
                # Place a transition portal
                px = self._gen_x
                py = GROUND_TOP - Portal.H
                p = Portal(px, py, new_form)
                self.portals.append(p)
                self._gen_x += Portal.W + TILE * 2
            self._form_section = new_form
            self._section_length = random.randint(6, 12)

    def _gen_cube_chunk(self, x0):
        diff = self._difficulty
        if diff < 0.2:
            pool = CUBE_EASY
        elif diff < 0.6:
            pool = CUBE_EASY + CUBE_MEDIUM
        else:
            pool = CUBE_MEDIUM + CUBE_HARD

        template = random.choice(pool)
        for item in template:
            kind = item[0]
            col = item[1]
            wx = x0 + col * TILE

            if kind == "block":
                row = item[2]
                wy = GROUND_TOP - (row + 1) * TILE
                self.blocks.append(Block(wx, wy))

            elif kind == "spike":
                row = item[2]
                wy = GROUND_TOP - (row + 1) * TILE
                self.spikes.append(Spike(wx, wy, flip=False))

            elif kind == "spikef":
                row = item[2]
                wy = row * TILE  # from top
                self.spikes.append(Spike(wx, wy, flip=True))

            elif kind == "orb":
                col2 = item[1]
                row = item[2]
                wx2 = x0 + col2 * TILE + TILE // 2
                wy = GROUND_TOP - (row + 1) * TILE - TILE // 2
                self.orbs.append(Orb(wx2, wy))

    def _gen_wave_chunk(self, x0):
        """Wave: add ceiling and floor spike corridors."""
        diff = self._difficulty
        gap = max(3, int(7 - diff * 4))  # gap in tiles
        for col in range(self.CHUNK_W):
            wx = x0 + col * TILE
            if random.random() < 0.35:
                # Ceiling spike
                self.spikes.append(Spike(wx, 0, flip=True))
            if random.random() < 0.35:
                # Floor spike
                self.spikes.append(Spike(wx, GROUND_TOP - TILE, flip=False))

    def _gen_ball_chunk(self, x0):
        """Ball: alternating floor/ceiling spikes."""
        diff = self._difficulty
        for col in range(self.CHUNK_W):
            wx = x0 + col * TILE
            r = random.random()
            if diff > 0.5:
                if r < 0.3:
                    self.spikes.append(Spike(wx, GROUND_TOP - TILE, flip=False))
                elif r < 0.6:
                    self.spikes.append(Spike(wx, 0, flip=True))
            else:
                if r < 0.2:
                    self.spikes.append(Spike(wx, GROUND_TOP - TILE, flip=False))
                elif r < 0.35:
                    self.spikes.append(Spike(wx, 0, flip=True))


# Patch Portal and Orb with a _draw_at helper so Level.draw() works cleanly

def _portal_draw_at(self, surface, screen_x):
    import pygame, math
    color = PORTAL_COLORS[self.form]
    r = pygame.Rect(screen_x, self.y, Portal.W, Portal.H)
    for expand in (14, 8, 3):
        gs = pygame.Surface((r.w + expand*2, r.h + expand*2), pygame.SRCALPHA)
        pygame.draw.rect(gs, (*color, 18),
                         (0, 0, r.w + expand*2, r.h + expand*2), border_radius=8)
        surface.blit(gs, (r.x - expand, r.y - expand))
    pygame.draw.rect(surface, color, r, border_radius=6)
    cx, cy = r.centerx, r.centery
    ar = math.radians(self._anim)
    for i in range(6):
        a = ar + i * math.tau / 6
        px = cx + int(math.cos(a) * 10)
        py = cy + int(math.sin(a) * 10)
        pygame.draw.circle(surface, C_WHITE, (px, py), 3)
    font = pygame.font.SysFont("monospace", 11, bold=True)
    label = {"cube": "■", "wave": "◆", "ball": "●"}[self.form]
    txt = font.render(label, True, C_WHITE)
    surface.blit(txt, txt.get_rect(center=(cx, cy)))

Portal._draw_at = _portal_draw_at


def _orb_draw_at(self, surface, screen_x):
    import pygame, math
    if self.collected:
        return
    color = C_YELLOW
    cx, cy = screen_x, self.y
    ar = math.radians(self._anim)
    r = Orb.R
    for gr in (r + 8, r + 4, r):
        gs = pygame.Surface((gr*2, gr*2), pygame.SRCALPHA)
        pygame.draw.circle(gs, (*color, 20), (gr, gr), gr)
        surface.blit(gs, (cx - gr, cy - gr))
    pygame.draw.circle(surface, color, (cx, cy), r)
    pygame.draw.circle(surface, C_WHITE, (cx, cy), r // 2)
    dx = cx + int(math.cos(ar) * (r + 5))
    dy = cy + int(math.sin(ar) * (r + 5))
    pygame.draw.circle(surface, C_WHITE, (dx, dy), 3)

Orb._draw_at = _orb_draw_at
