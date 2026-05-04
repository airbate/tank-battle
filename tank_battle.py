import pygame
import random
import sys

# 初始化 Pygame
pygame.init()

# 屏幕设置
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 40
FPS = 60

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
BROWN = (139, 69, 19)
DARK_GREEN = (0, 100, 0)

# 方向定义
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# 创建屏幕
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("坦克大战")
clock = pygame.time.Clock()


class Bullet:
    """子弹类"""
    def __init__(self, x, y, direction, speed=8, is_enemy=False):
        self.x = x
        self.y = y
        self.direction = direction
        self.speed = speed
        self.is_enemy = is_enemy
        self.width = 6
        self.height = 6
        self.active = True

    def move(self):
        self.x += self.direction[0] * self.speed
        self.y += self.direction[1] * self.speed

        # 检查是否超出屏幕
        if (self.x < 0 or self.x > SCREEN_WIDTH or
            self.y < 0 or self.y > SCREEN_HEIGHT):
            self.active = False

    def draw(self):
        color = RED if self.is_enemy else YELLOW
        pygame.draw.rect(screen, color,
                        (self.x - self.width//2, self.y - self.height//2,
                         self.width, self.height))

    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2,
                          self.width, self.height)


class Tank:
    """坦克基类"""
    def __init__(self, x, y, color, speed=3):
        self.x = x
        self.y = y
        self.width = 36
        self.height = 36
        self.color = color
        self.speed = speed
        self.direction = UP
        self.bullets = []
        self.shoot_cooldown = 0
        self.max_cooldown = 20
        self.alive = True
        self.hp = 1

    def move(self, walls, base, other_tanks):
        new_x = self.x + self.direction[0] * self.speed
        new_y = self.y + self.direction[1] * self.speed

        # 边界检查
        if new_x < 0 or new_x + self.width > SCREEN_WIDTH:
            return False
        if new_y < 0 or new_y + self.height > SCREEN_HEIGHT:
            return False

        new_rect = pygame.Rect(new_x, new_y, self.width, self.height)

        # 墙壁碰撞检查
        for wall in walls:
            if wall.alive and new_rect.colliderect(wall.get_rect()):
                return False

        # 基地碰撞检查
        if base and new_rect.colliderect(base.get_rect()):
            return False

        # 其他坦克碰撞检查
        for tank in other_tanks:
            if tank != self and tank.alive and new_rect.colliderect(tank.get_rect()):
                return False

        self.x = new_x
        self.y = new_y
        return True

    def shoot(self):
        if self.shoot_cooldown <= 0:
            # 从坦克前方发射子弹
            if self.direction == UP:
                bx, by = self.x + self.width//2, self.y
            elif self.direction == DOWN:
                bx, by = self.x + self.width//2, self.y + self.height
            elif self.direction == LEFT:
                bx, by = self.x, self.y + self.height//2
            else:  # RIGHT
                bx, by = self.x + self.width, self.y + self.height//2

            bullet = Bullet(bx, by, self.direction, is_enemy=isinstance(self, EnemyTank))
            self.bullets.append(bullet)
            self.shoot_cooldown = self.max_cooldown

    def update(self):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        for bullet in self.bullets[:]:
            bullet.move()
            if not bullet.active:
                self.bullets.remove(bullet)

    def draw(self):
        if not self.alive:
            return

        # 坦克主体
        pygame.draw.rect(screen, self.color,
                        (self.x + 2, self.y + 2, self.width - 4, self.height - 4))

        # 炮塔
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2

        if self.direction == UP:
            pygame.draw.rect(screen, GRAY, (center_x - 4, self.y - 8, 8, 20))
        elif self.direction == DOWN:
            pygame.draw.rect(screen, GRAY, (center_x - 4, center_y, 8, 20))
        elif self.direction == LEFT:
            pygame.draw.rect(screen, GRAY, (self.x - 8, center_y - 4, 20, 8))
        else:  # RIGHT
            pygame.draw.rect(screen, GRAY, (center_x, center_y - 4, 20, 8))

        # 中心圆
        pygame.draw.circle(screen, GRAY, (center_x, center_y), 8)

    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

    def hit(self):
        self.hp -= 1
        if self.hp <= 0:
            self.alive = False
            return True
        return False


class PlayerTank(Tank):
    """玩家坦克"""
    def __init__(self, x, y):
        super().__init__(x, y, GREEN, speed=4)
        self.hp = 3
        self.max_hp = 3
        self.lives = 3

    def respawn(self):
        self.x = SCREEN_WIDTH // 2 - self.width // 2
        self.y = SCREEN_HEIGHT - 80
        self.direction = UP
        self.alive = True
        self.hp = self.max_hp
        self.bullets.clear()
        self.shoot_cooldown = 60


class EnemyTank(Tank):
    """敌方坦克"""
    def __init__(self, x, y):
        super().__init__(x, y, RED, speed=2)
        self.move_timer = 0
        self.move_interval = random.randint(30, 90)
        self.shoot_chance = 0.02

    def ai_move(self, walls, base, all_tanks):
        self.move_timer += 1
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.move_interval = random.randint(30, 90)
            # 随机选择方向
            directions = [UP, DOWN, LEFT, RIGHT]
            # 有一定概率朝向玩家或基地
            if random.random() < 0.3 and all_tanks:
                player = all_tanks[0] if all_tanks else None
                if player and player.alive:
                    dx = player.x - self.x
                    dy = player.y - self.y
                    if abs(dx) > abs(dy):
                        self.direction = RIGHT if dx > 0 else LEFT
                    else:
                        self.direction = DOWN if dy > 0 else UP
                    return

            self.direction = random.choice(directions)

        # 尝试移动，如果撞墙则换方向
        if not self.move(walls, base, all_tanks):
            directions = [UP, DOWN, LEFT, RIGHT]
            self.direction = random.choice([d for d in directions if d != self.direction])

    def ai_shoot(self):
        if random.random() < self.shoot_chance:
            self.shoot()


class Wall:
    """砖墙类"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = TILE_SIZE
        self.height = TILE_SIZE
        self.alive = True
        self.hp = 1

    def draw(self):
        if not self.alive:
            return
        # 砖墙纹理
        pygame.draw.rect(screen, BROWN, (self.x, self.y, self.width, self.height))
        pygame.draw.rect(screen, ORANGE, (self.x, self.y, self.width, self.height), 2)
        # 砖块细节
        for i in range(0, self.width, 10):
            pygame.draw.line(screen, ORANGE, (self.x + i, self.y), (self.x + i, self.y + self.height), 1)
        for j in range(0, self.height, 10):
            pygame.draw.line(screen, ORANGE, (self.x, self.y + j), (self.x + self.width, self.y + j), 1)

    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)

    def hit(self):
        self.hp -= 1
        if self.hp <= 0:
            self.alive = False
            return True
        return False


class Base:
    """基地类"""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = TILE_SIZE * 2
        self.height = TILE_SIZE * 2
        self.alive = True

    def draw(self):
        if not self.alive:
            return
        # 基地外观（鹰标志）
        pygame.draw.rect(screen, DARK_GREEN, (self.x, self.y, self.width, self.height))
        pygame.draw.rect(screen, YELLOW, (self.x, self.y, self.width, self.height), 3)

        # 绘制鹰的形状
        center_x = self.x + self.width // 2
        center_y = self.y + self.height // 2

        # 鹰的身体
        pygame.draw.ellipse(screen, WHITE, (center_x - 12, center_y - 8, 24, 20))
        # 鹰的头
        pygame.draw.circle(screen, WHITE, (center_x, center_y - 12), 8)
        # 鹰的眼睛
        pygame.draw.circle(screen, BLACK, (center_x - 3, center_y - 14), 2)
        pygame.draw.circle(screen, BLACK, (center_x + 3, center_y - 14), 2)
        # 鹰的喙
        pygame.draw.polygon(screen, ORANGE, [
            (center_x, center_y - 10),
            (center_x - 3, center_y - 6),
            (center_x + 3, center_y - 6)
        ])
        # 鹰的翅膀
        pygame.draw.polygon(screen, WHITE, [
            (center_x - 12, center_y - 2),
            (center_x - 20, center_y + 8),
            (center_x - 12, center_y + 8)
        ])
        pygame.draw.polygon(screen, WHITE, [
            (center_x + 12, center_y - 2),
            (center_x + 20, center_y + 8),
            (center_x + 12, center_y + 8)
        ])

    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.width, self.height)


class Game:
    """游戏主类"""
    def __init__(self):
        self.reset_game()

    def reset_game(self):
        self.player = PlayerTank(SCREEN_WIDTH // 2 - 18, SCREEN_HEIGHT - 80)
        self.enemies = []
        self.walls = []
        self.base = None
        self.score = 0
        self.game_over = False
        self.victory = False
        self.enemy_spawn_timer = 0
        self.max_enemies = 3
        self.enemies_killed = 0
        self.total_enemies = 10  # 总共需要消灭的敌人数量

        self.create_map()
        self.spawn_enemies()

    def create_map(self):
        """创建游戏地图"""
        # 创建基地
        self.base = Base(SCREEN_WIDTH // 2 - TILE_SIZE, SCREEN_HEIGHT - TILE_SIZE * 3)

        # 创建围墙保护基地
        base_x = self.base.x
        base_y = self.base.y

        # 基地周围的墙
        for i in range(-1, 3):
            self.walls.append(Wall(base_x + i * TILE_SIZE, base_y - TILE_SIZE))
        for j in range(0, 3):
            self.walls.append(Wall(base_x - TILE_SIZE, base_y + j * TILE_SIZE))
            self.walls.append(Wall(base_x + 2 * TILE_SIZE, base_y + j * TILE_SIZE))

        # 随机生成其他墙壁
        wall_positions = []
        for row in range(2, 12):
            for col in range(1, 19):
                x = col * TILE_SIZE
                y = row * TILE_SIZE

                # 避免在基地和玩家出生点附近生成墙
                if (abs(x - self.player.x) < 80 and abs(y - self.player.y) < 80):
                    continue
                if (abs(x - base_x) < 120 and abs(y - base_y) < 120):
                    continue

                if random.random() < 0.15:
                    wall_positions.append((x, y))

        for pos in wall_positions:
            self.walls.append(Wall(pos[0], pos[1]))

    def spawn_enemies(self):
        """生成敌方坦克"""
        spawn_points = [
            (50, 50),
            (SCREEN_WIDTH - 90, 50),
            (SCREEN_WIDTH // 2 - 20, 50)
        ]

        for point in spawn_points:
            if len(self.enemies) < self.max_enemies:
                enemy = EnemyTank(point[0], point[1])
                self.enemies.append(enemy)

    def check_collisions(self):
        """检查碰撞"""
        # 玩家子弹
        for bullet in self.player.bullets[:]:
            bullet_rect = bullet.get_rect()

            # 检查击中敌人
            for enemy in self.enemies:
                if enemy.alive and bullet_rect.colliderect(enemy.get_rect()):
                    bullet.active = False
                    if enemy.hit():
                        self.score += 100
                        self.enemies_killed += 1
                        # 检查胜利条件
                        if self.enemies_killed >= self.total_enemies:
                            self.victory = True
                            self.game_over = True
                    break

            # 检查击中墙壁
            for wall in self.walls:
                if wall.alive and bullet_rect.colliderect(wall.get_rect()):
                    bullet.active = False
                    wall.hit()
                    self.score += 10
                    break

        # 敌人子弹
        for enemy in self.enemies:
            for bullet in enemy.bullets[:]:
                bullet_rect = bullet.get_rect()

                # 检查击中玩家
                if self.player.alive and bullet_rect.colliderect(self.player.get_rect()):
                    bullet.active = False
                    if self.player.hit():
                        self.player.lives -= 1
                        if self.player.lives > 0:
                            self.player.respawn()
                        else:
                            self.game_over = True
                    break

                # 检查击中墙壁
                for wall in self.walls:
                    if wall.alive and bullet_rect.colliderect(wall.get_rect()):
                        bullet.active = False
                        wall.hit()
                        break

                # 检查击中基地
                if self.base.alive and bullet_rect.colliderect(self.base.get_rect()):
                    bullet.active = False
                    self.base.alive = False
                    self.game_over = True
                    break

    def update(self):
        if self.game_over:
            return

        # 更新玩家
        if self.player.alive:
            self.player.update()

        # 更新敌人
        for enemy in self.enemies[:]:
            if enemy.alive:
                enemy.ai_move(self.walls, self.base, [self.player] + self.enemies)
                enemy.ai_shoot()
                enemy.update()
            else:
                self.enemies.remove(enemy)

        # 补充敌人
        self.enemy_spawn_timer += 1
        if self.enemy_spawn_timer >= 180:  # 每3秒检查一次
            self.enemy_spawn_timer = 0
            if len(self.enemies) < self.max_enemies and self.enemies_killed + len(self.enemies) < self.total_enemies:
                spawn_points = [
                    (50, 50),
                    (SCREEN_WIDTH - 90, 50),
                    (SCREEN_WIDTH // 2 - 20, 50)
                ]
                point = random.choice(spawn_points)
                enemy = EnemyTank(point[0], point[1])
                self.enemies.append(enemy)

        self.check_collisions()

    def draw_ui(self):
        """绘制 UI"""
        font = pygame.font.SysFont("simhei", 24)

        # 分数
        score_text = font.render(f"分数: {self.score}", True, WHITE)
        screen.blit(score_text, (10, 10))

        # 生命值
        lives_text = font.render(f"生命: {self.player.lives}", True, GREEN)
        screen.blit(lives_text, (200, 10))

        # 敌人剩余
        remaining = self.total_enemies - self.enemies_killed
        enemy_text = font.render(f"剩余敌人: {remaining}", True, RED)
        screen.blit(enemy_text, (350, 10))

        # 基地状态
        if self.base.alive:
            base_text = font.render("基地: 安全", True, GREEN)
        else:
            base_text = font.render("基地: 被毁", True, RED)
        screen.blit(base_text, (550, 10))

    def draw_game_over(self):
        """绘制游戏结束画面"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))

        font_large = pygame.font.SysFont("simhei", 64)
        font_small = pygame.font.SysFont("simhei", 32)

        if self.victory:
            text = font_large.render("胜利!", True, GREEN)
        else:
            text = font_large.render("游戏结束", True, RED)

        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
        screen.blit(text, text_rect)

        score_text = font_small.render(f"最终分数: {self.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
        screen.blit(score_text, score_rect)

        restart_text = font_small.render("按 R 重新开始", True, YELLOW)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80))
        screen.blit(restart_text, restart_rect)

    def draw(self):
        screen.fill(BLACK)

        # 绘制网格背景
        for x in range(0, SCREEN_WIDTH, TILE_SIZE):
            pygame.draw.line(screen, (30, 30, 30), (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, TILE_SIZE):
            pygame.draw.line(screen, (30, 30, 30), (0, y), (SCREEN_WIDTH, y))

        # 绘制基地
        if self.base:
            self.base.draw()

        # 绘制墙壁
        for wall in self.walls:
            wall.draw()

        # 绘制玩家
        if self.player.alive:
            self.player.draw()
            for bullet in self.player.bullets:
                bullet.draw()

        # 绘制敌人
        for enemy in self.enemies:
            if enemy.alive:
                enemy.draw()
                for bullet in enemy.bullets:
                    bullet.draw()

        # 绘制 UI
        self.draw_ui()

        # 绘制游戏结束画面
        if self.game_over:
            self.draw_game_over()

    def handle_input(self):
        keys = pygame.key.get_pressed()

        if self.game_over:
            if keys[pygame.K_r]:
                self.reset_game()
            return

        if not self.player.alive:
            return

        # 移动控制
        moved = False
        if keys[pygame.K_UP]:
            self.player.direction = UP
            moved = True
        elif keys[pygame.K_DOWN]:
            self.player.direction = DOWN
            moved = True
        elif keys[pygame.K_LEFT]:
            self.player.direction = LEFT
            moved = True
        elif keys[pygame.K_RIGHT]:
            self.player.direction = RIGHT
            moved = True

        if moved:
            self.player.move(self.walls, self.base, [self.player] + self.enemies)

        # 射击
        if keys[pygame.K_SPACE]:
            self.player.shoot()


def main():
    game = Game()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        game.handle_input()
        game.update()
        game.draw()

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
