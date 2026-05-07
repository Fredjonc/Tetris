import pygame
import random
import sys
 
# --- Constants ---
COLS, ROWS = 10, 20
CELL = 32
SIDEBAR = 180
WIDTH = COLS * CELL + SIDEBAR
HEIGHT = ROWS * CELL
FPS = 60
 
COLORS = {
    'bg':       (15,  15,  20),
    'grid':     (30,  30,  40),
    'border':   (60,  60,  80),
    'text':     (220, 220, 230),
    'dimtext':  (120, 120, 140),
    'I': (0,   240, 240),
    'O': (240, 240,   0),
    'T': (160,   0, 240),
    'S': (0,   240,   0),
    'Z': (240,   0,   0),
    'J': (0,    80, 240),
    'L': (240, 160,   0),
    'ghost': (60, 60, 80),
}
 
TETROMINOES = {
    'I': [[(0,1),(1,1),(2,1),(3,1)],
          [(2,0),(2,1),(2,2),(2,3)]],
    'O': [[(1,0),(2,0),(1,1),(2,1)]],
    'T': [[(1,0),(0,1),(1,1),(2,1)],
          [(1,0),(1,1),(2,1),(1,2)],
          [(0,1),(1,1),(2,1),(1,2)],
          [(1,0),(0,1),(1,1),(1,2)]],
    'S': [[(1,0),(2,0),(0,1),(1,1)],
          [(1,0),(1,1),(2,1),(2,2)]],
    'Z': [[(0,0),(1,0),(1,1),(2,1)],
          [(2,0),(1,1),(2,1),(1,2)]],
    'J': [[(0,0),(0,1),(1,1),(2,1)],
          [(1,0),(2,0),(1,1),(1,2)],
          [(0,1),(1,1),(2,1),(2,2)],
          [(1,0),(1,1),(0,2),(1,2)]],
    'L': [[(2,0),(0,1),(1,1),(2,1)],
          [(1,0),(1,1),(1,2),(2,2)],
          [(0,1),(1,1),(2,1),(0,2)],
          [(0,0),(1,0),(1,1),(1,2)]],
}
 
LEVEL_SPEEDS = [800, 720, 630, 550, 470, 380, 300, 220, 130, 100, 80]
 
 
class Piece:
    def __init__(self, kind=None):
        self.kind = kind or random.choice(list(TETROMINOES))
        self.rotations = TETROMINOES[self.kind]
        self.rot = 0
        self.x = 3
        self.y = 0
 
    @property
    def cells(self):
        return [(self.x + dx, self.y + dy) for dx, dy in self.rotations[self.rot]]
 
    def rotated(self, delta=1):
        p = Piece(self.kind)
        p.rot = (self.rot + delta) % len(self.rotations)
        p.x, p.y = self.x, self.y
        return p
 
    def moved(self, dx=0, dy=0):
        p = Piece(self.kind)
        p.rot = self.rot
        p.x = self.x + dx
        p.y = self.y + dy
        return p
 
 
class Board:
    def __init__(self):
        self.grid = [[None] * COLS for _ in range(ROWS)]
 
    def valid(self, piece):
        for x, y in piece.cells:
            if x < 0 or x >= COLS or y >= ROWS:
                return False
            if y >= 0 and self.grid[y][x]:
                return False
        return True
 
    def lock(self, piece):
        for x, y in piece.cells:
            if 0 <= y < ROWS:
                self.grid[y][x] = piece.kind
 
    def clear_lines(self):
        full = [i for i, row in enumerate(self.grid) if all(row)]
        for i in full:
            del self.grid[i]
            self.grid.insert(0, [None] * COLS)
        return len(full)
 
    def topped_out(self):
        return any(self.grid[0])
 
 
class Game:
    def __init__(self):
        self.board = Board()
        self.bag = []
        self.current = self._next_piece()
        self.next = self._next_piece()
        self.held = None
        self.hold_used = False
        self.score = 0
        self.lines = 0
        self.level = 1
        self.fall_timer = 0
        self.lock_delay = 0
        self.lock_max = 500
        self.on_ground = False
        self.game_over = False
        self.paused = False
        self.line_score = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}
 
    def _next_piece(self):
        if not self.bag:
            self.bag = list(TETROMINOES.keys()) * 1
            random.shuffle(self.bag)
        return Piece(self.bag.pop())
 
    def _drop_speed(self):
        idx = min(self.level - 1, len(LEVEL_SPEEDS) - 1)
        return LEVEL_SPEEDS[idx]
 
    def ghost(self):
        g = Piece(self.current.kind)
        g.rot = self.current.rot
        g.x, g.y = self.current.x, self.current.y
        while self.board.valid(g.moved(dy=1)):
            g.y += 1
        return g
 
    def move(self, dx):
        moved = self.current.moved(dx=dx)
        if self.board.valid(moved):
            self.current = moved
 
    def rotate(self, delta=1):
        rotated = self.current.rotated(delta)
        # Simple wall kick: try 0, ±1, ±2
        for kick in [0, -1, 1, -2, 2]:
            kicked = rotated.moved(dx=kick)
            if self.board.valid(kicked):
                self.current = kicked
                return
 
    def soft_drop(self):
        moved = self.current.moved(dy=1)
        if self.board.valid(moved):
            self.current = moved
            self.score += 1
            return True
        return False
 
    def hard_drop(self):
        dropped = 0
        while self.board.valid(self.current.moved(dy=1)):
            self.current.y += 1
            dropped += 1
        self.score += dropped * 2
        self._lock_piece()
 
    def hold(self):
        if self.hold_used:
            return
        if self.held is None:
            self.held = self.current.kind
            self.current = self.next
            self.next = self._next_piece()
        else:
            self.held, kind = self.current.kind, self.held
            self.current = Piece(kind)
        self.hold_used = True
 
    def _lock_piece(self):
        self.board.lock(self.current)
        cleared = self.board.clear_lines()
        self.lines += cleared
        self.score += self.line_score.get(cleared, 0) * self.level
        self.level = self.lines // 10 + 1
        self.current = self.next
        self.next = self._next_piece()
        self.hold_used = False
        self.on_ground = False
        self.lock_delay = 0
        if self.board.topped_out():
            self.game_over = True
 
    def update(self, dt):
        if self.game_over or self.paused:
            return
        self.fall_timer += dt
        on_ground_now = not self.board.valid(self.current.moved(dy=1))
 
        if on_ground_now:
            self.lock_delay += dt
            if self.lock_delay >= self.lock_max:
                self._lock_piece()
        else:
            self.lock_delay = 0
            if self.fall_timer >= self._drop_speed():
                self.fall_timer = 0
                self.current.y += 1
 
 
# --- Drawing ---
 
def draw_cell(surf, x, y, color, alpha=255, offset_x=0, offset_y=0):
    px = offset_x + x * CELL
    py = offset_y + y * CELL
    rect = pygame.Rect(px + 1, py + 1, CELL - 2, CELL - 2)
    if alpha < 255:
        s = pygame.Surface((CELL - 2, CELL - 2), pygame.SRCALPHA)
        s.fill((*color, alpha))
        surf.blit(s, (px + 1, py + 1))
    else:
        pygame.draw.rect(surf, color, rect, border_radius=3)
        highlight = tuple(min(255, c + 60) for c in color)
        pygame.draw.rect(surf, highlight, rect, width=1, border_radius=3)
 
 
def draw_board(surf, board, ox, oy):
    # Grid lines
    for r in range(ROWS):
        for c in range(COLS):
            pygame.draw.rect(surf, COLORS['grid'],
                             (ox + c * CELL, oy + r * CELL, CELL, CELL), 1)
    # Locked pieces
    for r, row in enumerate(board.grid):
        for c, kind in enumerate(row):
            if kind:
                draw_cell(surf, c, r, COLORS[kind], offset_x=ox, offset_y=oy)
 
 
def draw_piece(surf, piece, ox, oy, ghost=False):
    color = COLORS['ghost'] if ghost else COLORS[piece.kind]
    alpha = 255 if not ghost else 255
    for x, y in piece.cells:
        if y >= 0:
            if ghost:
                draw_cell(surf, x, y, color, offset_x=ox, offset_y=oy)
                # Draw outline only for ghost
                px, py = ox + x * CELL + 1, oy + y * CELL + 1
                pygame.draw.rect(surf, COLORS[piece.kind],
                                 (px, py, CELL - 2, CELL - 2), 2, border_radius=3)
            else:
                draw_cell(surf, x, y, color, offset_x=ox, offset_y=oy)
 
 
def draw_mini_piece(surf, kind, cx, cy):
    """Draw a small preview of a piece centered at (cx, cy)."""
    cells = TETROMINOES[kind][0]
    xs = [x for x, y in cells]
    ys = [y for x, y in cells]
    w = (max(xs) - min(xs) + 1)
    h = (max(ys) - min(ys) + 1)
    s = 22  # mini cell size
    ox = cx - w * s // 2
    oy = cy - h * s // 2
    for x, y in cells:
        rx = ox + (x - min(xs)) * s
        ry = oy + (y - min(ys)) * s
        rect = pygame.Rect(rx + 1, ry + 1, s - 2, s - 2)
        pygame.draw.rect(surf, COLORS[kind], rect, border_radius=2)
        highlight = tuple(min(255, c + 60) for c in COLORS[kind])
        pygame.draw.rect(surf, highlight, rect, width=1, border_radius=2)
 
 
def draw_sidebar(surf, game, font, small_font, ox):
    x = ox + 10
    w = SIDEBAR - 20
 
    def label(text, y, color=COLORS['dimtext']):
        s = small_font.render(text, True, color)
        surf.blit(s, (x, y))
 
    def value(text, y, color=COLORS['text']):
        s = font.render(text, True, color)
        surf.blit(s, (x, y))
 
    # NEXT
    label("NEXT", 20)
    pygame.draw.rect(surf, COLORS['border'], (x, 38, w, 80), 1, border_radius=4)
    if game.next:
        draw_mini_piece(surf, game.next.kind, ox + SIDEBAR // 2, 78)
 
    # HOLD
    label("HOLD", 130)
    pygame.draw.rect(surf, COLORS['border'], (x, 148, w, 80), 1, border_radius=4)
    if game.held:
        col = COLORS['dimtext'] if game.hold_used else COLORS[game.held]
        # draw with dimmed color if used
        cells = TETROMINOES[game.held][0]
        xs2 = [cx for cx, cy in cells]
        ys2 = [cy for cx, cy in cells]
        s = 22
        bx = ox + SIDEBAR // 2 - (max(xs2) - min(xs2) + 1) * s // 2
        by = 188 - (max(ys2) - min(ys2) + 1) * s // 2
        for cx2, cy2 in cells:
            rx = bx + (cx2 - min(xs2)) * s
            ry = by + (cy2 - min(ys2)) * s
            rect = pygame.Rect(rx + 1, ry + 1, s - 2, s - 2)
            draw_col = COLORS['dimtext'] if game.hold_used else COLORS[game.held]
            pygame.draw.rect(surf, draw_col, rect, border_radius=2)
 
    # SCORE
    label("SCORE", 250)
    value(str(game.score), 268)
 
    # LINES
    label("LINES", 310)
    value(str(game.lines), 328)
 
    # LEVEL
    label("LEVEL", 370)
    value(str(game.level), 388)
 
    # Controls hint
    hints = [
        ("A D", "Move"),
        ("Q / E", "Rotate"),
        ("↓", "Soft drop"),
        ("Space", "Hard drop"),
        ("C", "Hold"),
        ("F", "Pause"),
    ]
    y_hint = HEIGHT - len(hints) * 18 - 50
    for key, action in hints:
        ks = small_font.render(key, True, COLORS['dimtext'])
        vs = small_font.render(action, True, (80, 80, 100))
        surf.blit(ks, (x, y_hint))
        surf.blit(vs, (x + 55, y_hint))
        y_hint += 18
 
 
def draw_overlay(surf, text, subtext, font, small_font):
    overlay = pygame.Surface((COLS * CELL, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 170))
    surf.blit(overlay, (0, 0))
    t = font.render(text, True, COLORS['text'])
    surf.blit(t, (COLS * CELL // 2 - t.get_width() // 2, HEIGHT // 2 - 30))
    s = small_font.render(subtext, True, COLORS['dimtext'])
    surf.blit(s, (COLS * CELL // 2 - s.get_width() // 2, HEIGHT // 2 + 10))
 
 
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("TETRIS")
    clock = pygame.time.Clock()
 
    font = pygame.font.SysFont("monospace", 22, bold=True)
    small_font = pygame.font.SysFont("monospace", 13)
    title_font = pygame.font.SysFont("monospace", 30, bold=True)
 
    # DAS (Delayed Auto Shift) settings
    DAS_DELAY = 170  # ms before auto-repeat
    DAS_REPEAT = 50  # ms between repeats
    das_dir = 0
    das_timer = 0
    das_active = False
 
    game = Game()
 
    while True:
        dt = clock.tick(FPS)
 
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
 
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_f:
                    game.paused = not game.paused
 
                if game.game_over:
                    if event.key == pygame.K_r:
                        game = Game()
                    continue
 
                if game.paused:
                    continue
 
                if event.key in (pygame.K_a, pygame.K_d):
                    dx = -1 if event.key == pygame.K_a else 1
                    game.move(dx)
                    das_dir = dx
                    das_timer = 0
                    das_active = False
 
                elif event.key in (pygame.K_UP, pygame.K_e):
                    game.rotate(1)
                elif event.key == pygame.K_q:
                    game.rotate(-1)
                elif event.key == pygame.K_DOWN:
                    game.soft_drop()
                elif event.key == pygame.K_SPACE:
                    game.hard_drop()
                elif event.key == pygame.K_c:
                    game.hold()
 
            if event.type == pygame.KEYUP:
                if event.key in (pygame.K_a, pygame.K_d):
                    das_dir = 0
                    das_active = False
 
        # DAS handling
        if das_dir != 0 and not game.game_over and not game.paused:
            das_timer += dt
            if not das_active:
                if das_timer >= DAS_DELAY:
                    das_active = True
                    das_timer = 0
            else:
                if das_timer >= DAS_REPEAT:
                    das_timer = 0
                    game.move(das_dir)
 
        game.update(dt)
 
        # --- Draw ---
        screen.fill(COLORS['bg'])
 
        # Board border
        pygame.draw.rect(screen, COLORS['border'],
                         (-1, -1, COLS * CELL + 2, HEIGHT + 2), 2)
 
        draw_board(screen, game.board, 0, 0)
 
        # Ghost
        ghost = game.ghost()
        draw_piece(screen, ghost, 0, 0, ghost=True)
 
        # Current piece
        draw_piece(screen, game.current, 0, 0)
 
        # Sidebar background
        pygame.draw.rect(screen, (20, 20, 28),
                         (COLS * CELL, 0, SIDEBAR, HEIGHT))
        pygame.draw.line(screen, COLORS['border'],
                         (COLS * CELL, 0), (COLS * CELL, HEIGHT), 2)
 
        draw_sidebar(screen, game, font, small_font, COLS * CELL)
 
        # Title
        t = title_font.render("TETRIS", True, COLORS['text'])
        screen.blit(t, (COLS * CELL + SIDEBAR // 2 - t.get_width() // 2, HEIGHT - 40))
 
        if game.paused:
            draw_overlay(screen, "PAUSED", "Press P to resume", font, small_font)
 
        if game.game_over:
            draw_overlay(screen, "GAME OVER",
                         f"Score: {game.score}  |  Press R to restart",
                         font, small_font)
 
        pygame.display.flip()
 
 
if __name__ == "__main__":
    main()