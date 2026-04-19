WIDTH, HEIGHT = 800, 600
FPS = 60
TITLE = "GeoPytri"

TILE = 40
GROUND_TOP = HEIGHT - TILE          # y=560 — top surface of ground row
PLAYFIELD_H = GROUND_TOP            # 0..GROUND_TOP is playable

GRAVITY = 0.72
JUMP_VEL = -14.8
DOUBLE_JUMP_VEL = -12.5
WAVE_SPEED = 5.2
BALL_FLIP_VEL = -5.0
TERMINAL_VEL = 20.0

BASE_SCROLL = 5.5
MAX_SCROLL = 11.0
SCROLL_ACCEL = 0.0004               # speed creep per frame

PLAYER_SPAWN_X = 140
PLAYER_W = 34
PLAYER_H = 34

TRAIL_MAX = 14
TRAIL_STEP = 3                      # frames between trail snapshots

# Form IDs
CUBE = "cube"
WAVE = "wave"
BALL = "ball"

# Colors
C_BG       = (6, 6, 16)
C_GROUND   = (22, 22, 50)
C_BLOCK    = (50, 70, 185)
C_BLOCK_HI = (80, 110, 220)
C_SPIKE    = (190, 50, 50)
C_SPIKE_HI = (240, 100, 100)
C_WHITE    = (255, 255, 255)
C_YELLOW   = (255, 220, 55)
C_CYAN     = (55, 220, 255)
C_MAGENTA  = (220, 55, 200)
C_GREEN    = (55, 215, 100)
C_ORANGE   = (255, 140, 35)
C_PURPLE   = (145, 55, 225)
C_RED      = (225, 55, 55)

PORTAL_COLORS = {
    CUBE: C_CYAN,
    WAVE: C_ORANGE,
    BALL: C_GREEN,
}

# Beat BPM (cosmetic pulsing, no audio needed)
BEAT_BPM = 128
BEAT_INTERVAL = int(FPS * 60 / BEAT_BPM)  # frames per beat
