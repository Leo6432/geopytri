import pygame
import random
import math


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "r", "g", "b")

    def __init__(self, x, y, color, vx, vy, life, size):
        self.x = float(x)
        self.y = float(y)
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.size = size
        self.r, self.g, self.b = color[0], color[1], color[2]

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.18
        self.life -= 1

    def draw(self, surface):
        alpha = int(255 * self.life / self.max_life)
        s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (self.r, self.g, self.b, alpha),
                           (self.size, self.size), self.size)
        surface.blit(s, (int(self.x) - self.size, int(self.y) - self.size))


class ParticleSystem:
    def __init__(self):
        self._pool: list[Particle] = []

    def emit(self, x, y, color, count=6,
             vx_r=(-2.0, 2.0), vy_r=(-4.0, -0.5),
             life_r=(15, 35), size_r=(2, 5)):
        for _ in range(count):
            self._pool.append(Particle(
                x, y, color,
                random.uniform(*vx_r),
                random.uniform(*vy_r),
                random.randint(*life_r),
                random.randint(*size_r),
            ))

    def explode(self, x, y, color, count=24):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(1.5, 7.0)
            self._pool.append(Particle(
                x, y, color,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                random.randint(25, 55),
                random.randint(3, 7),
            ))

    def update(self):
        alive = []
        for p in self._pool:
            p.update()
            if p.life > 0:
                alive.append(p)
        self._pool = alive

    def draw(self, surface):
        for p in self._pool:
            p.draw(surface)

    def clear(self):
        self._pool = []

    def __len__(self):
        return len(self._pool)
