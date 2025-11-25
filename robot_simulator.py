import pygame
import math
import random
from udpserver import UDPServer
import json

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Screen settings
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Advanced Phone-Controlled Robot Simulator")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (160, 32, 240)
GRAY = (200, 200, 200)
DARK_GRAY = (100, 100, 100)

# World settings (larger map)
WORLD_WIDTH = 2000
WORLD_HEIGHT = 1500

# Camera offset for following robot
camera_x = 0
camera_y = 0

# Robot properties
robot_x = WORLD_WIDTH // 2
robot_y = WORLD_HEIGHT // 2
robot_angle = 0
robot_speed = 0
robot_size = 30
max_speed = 5

# Game state
score = 0
targets_collected = 0
game_time = 0

# Smoothing variables
smooth_tilt_x = 0
smooth_tilt_y = 0
smoothing_factor = 0.15
raw_tilt_x = 0
raw_tilt_y = 0

# Trail settings
trail_points = []
max_trail_length = 100

# Obstacles (walls)
obstacles = [
    pygame.Rect(300, 200, 200, 30),
    pygame.Rect(700, 400, 30, 200),
    pygame.Rect(1000, 300, 150, 30),
    pygame.Rect(500, 700, 30, 200),
    pygame.Rect(1200, 600, 200, 30),
    pygame.Rect(300, 900, 30, 150),
    pygame.Rect(1500, 400, 30, 300),
    pygame.Rect(800, 1000, 250, 30),
]

# Targets (collectibles)
targets = []
for _ in range(10):
    x = random.randint(100, WORLD_WIDTH - 100)
    y = random.randint(100, WORLD_HEIGHT - 100)
    targets.append(pygame.Rect(x, y, 20, 20))

# Sound effects (simple beep generation)
# Sound effect - simple beep
def play_collect_sound():
    # Creates a simple beep using frequency
    frequency = 800  # Hz
    duration = 100  # milliseconds
    # Simple print fallback if sound fails
    print("🔊 *BEEP*")


# UDP Server callback
def onData(data):
    global raw_tilt_x, raw_tilt_y
    try:
        jsonData = json.loads(data)
        sensorType = jsonData["type"]
        values = jsonData.get("values", [])
        
        if sensorType == "android.sensor.accelerometer" and len(values) >= 2:
            raw_tilt_x = values[0]
            raw_tilt_y = values[1]
    except Exception as e:
        pass

# Start UDP server
server = UDPServer(address=("0.0.0.0", 8080))
server.setDataCallBack(onData)
server.start()

# Game clock
clock = pygame.time.Clock()
running = True

print("🎮 ADVANCED ROBOT SIMULATOR")
print("=" * 50)
print("📱 Tilt your phone to control the robot")
print("🎯 Collect yellow targets (+10 points)")
print("🚧 Avoid red obstacles")
print("🎨 Watch your trail")
print("📹 Camera follows your robot")
print("=" * 50)

while running:
    dt = clock.tick(60) / 1000.0  # Delta time in seconds
    game_time += dt
    
    # Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    
    # Apply exponential smoothing
    smooth_tilt_x = smooth_tilt_x + smoothing_factor * (raw_tilt_x - smooth_tilt_x)
    smooth_tilt_y = smooth_tilt_y + smoothing_factor * (raw_tilt_y - smooth_tilt_y)
    
    # Dead zone
    dead_zone = 0.5
    if abs(smooth_tilt_x) < dead_zone:
        smooth_tilt_x = 0
    if abs(smooth_tilt_y) < dead_zone:
        smooth_tilt_y = 0
    
    # Update robot
    robot_speed = -smooth_tilt_y * 0.5
    robot_angle += smooth_tilt_x * 0.8
    robot_speed = max(-max_speed, min(max_speed, robot_speed))
    
    # Calculate new position
    rad_angle = math.radians(robot_angle)
    new_x = robot_x + robot_speed * math.cos(rad_angle)
    new_y = robot_y + robot_speed * math.sin(rad_angle)
    
    # Create robot rectangle for collision
    robot_rect = pygame.Rect(new_x - robot_size//2, new_y - robot_size//2, robot_size, robot_size)
    
    # Check collision with obstacles
    collision = False
    for obstacle in obstacles:
        if robot_rect.colliderect(obstacle):
            collision = True
            break
    
    # Update position if no collision
    if not collision:
        robot_x = new_x
        robot_y = new_y
        
        # Add to trail
        if len(trail_points) == 0 or math.dist((robot_x, robot_y), trail_points[-1]) > 5:
            trail_points.append((robot_x, robot_y))
            if len(trail_points) > max_trail_length:
                trail_points.pop(0)
    
    # Keep robot in world bounds
    robot_x = max(robot_size, min(WORLD_WIDTH - robot_size, robot_x))
    robot_y = max(robot_size, min(WORLD_HEIGHT - robot_size, robot_y))
    
    # Check target collection
    for target in targets[:]:
        if robot_rect.colliderect(target):
            targets.remove(target)
            score += 10
            targets_collected += 1
            play_collect_sound()
            print(f"🎯 Target collected! Score: {score}")
            
            # Check if game is won
            if len(targets) == 0:
                print("\n" + "="*50)
                print("🎉 CONGRATULATIONS! YOU WIN! 🎉")
                print(f"Final Score: {score}")
                print(f"Time: {int(game_time)}s")
                print("="*50)
            running = False
    
    # Camera follow (smooth following)
    target_camera_x = robot_x - SCREEN_WIDTH // 2
    target_camera_y = robot_y - SCREEN_HEIGHT // 2
    camera_x += (target_camera_x - camera_x) * 0.1
    camera_y += (target_camera_y - camera_y) * 0.1
    
    # Clamp camera to world bounds
    camera_x = max(0, min(WORLD_WIDTH - SCREEN_WIDTH, camera_x))
    camera_y = max(0, min(WORLD_HEIGHT - SCREEN_HEIGHT, camera_y))
    
    # === DRAWING ===
    screen.fill(WHITE)
    
    # Draw grid
    grid_spacing = 50
    for x in range(0, WORLD_WIDTH, grid_spacing):
        screen_x = x - camera_x
        if 0 <= screen_x <= SCREEN_WIDTH:
            pygame.draw.line(screen, GRAY, (screen_x, 0), (screen_x, SCREEN_HEIGHT), 1)
    for y in range(0, WORLD_HEIGHT, grid_spacing):
        screen_y = y - camera_y
        if 0 <= screen_y <= SCREEN_HEIGHT:
            pygame.draw.line(screen, GRAY, (0, screen_y), (SCREEN_WIDTH, screen_y), 1)
    
    # Draw trail
    for i in range(len(trail_points) - 1):
        start_pos = (trail_points[i][0] - camera_x, trail_points[i][1] - camera_y)
        end_pos = (trail_points[i+1][0] - camera_x, trail_points[i+1][1] - camera_y)
        alpha = int(255 * (i / len(trail_points)))
        color = (100, 150, 255, alpha)
        pygame.draw.line(screen, color[:3], start_pos, end_pos, 2)
    
    # Draw obstacles
    for obstacle in obstacles:
        obstacle_rect = pygame.Rect(obstacle.x - camera_x, obstacle.y - camera_y, 
                                    obstacle.width, obstacle.height)
        pygame.draw.rect(screen, RED, obstacle_rect)
        pygame.draw.rect(screen, DARK_GRAY, obstacle_rect, 3)
    
    # Draw targets
    for target in targets:
        target_pos = (target.x - camera_x, target.y - camera_y)
        pygame.draw.circle(screen, YELLOW, target_pos, 10)
        pygame.draw.circle(screen, ORANGE, target_pos, 10, 2)
    
    # Draw robot
    screen_x = robot_x - camera_x
    screen_y = robot_y - camera_y
    points = [
        (screen_x + robot_size * math.cos(rad_angle),
         screen_y + robot_size * math.sin(rad_angle)),
        (screen_x + robot_size * math.cos(rad_angle + 2.4),
         screen_y + robot_size * math.sin(rad_angle + 2.4)),
        (screen_x + robot_size * math.cos(rad_angle - 2.4),
         screen_y + robot_size * math.sin(rad_angle - 2.4))
    ]
    pygame.draw.polygon(screen, BLUE, points)
    pygame.draw.circle(screen, RED, (int(screen_x), int(screen_y)), 5)
    
    # Draw HUD (always on screen)
    pygame.draw.rect(screen, (240, 240, 240, 200), (5, 5, 280, 150))
    pygame.draw.rect(screen, BLACK, (5, 5, 280, 150), 2)
    
    font = pygame.font.Font(None, 24)
    font_large = pygame.font.Font(None, 32)
    
    texts = [
        font_large.render(f"SCORE: {score}", True, GREEN),
        font.render(f"Targets: {targets_collected}/{targets_collected + len(targets)}", True, BLACK),
        font.render(f"Time: {int(game_time)}s", True, BLACK),
        font.render(f"Tilt X: {smooth_tilt_x:.2f}", True, BLACK),
        font.render(f"Tilt Y: {smooth_tilt_y:.2f}", True, BLACK),
        font.render(f"Position: ({int(robot_x)}, {int(robot_y)})", True, BLUE),
    ]
    
    y_offset = 15
    for text in texts:
        screen.blit(text, (15, y_offset))
        y_offset += 23
    
    # Update display
    pygame.display.flip()
# Game Over Screen
if len(targets) == 0:
    game_over_screen = True
    while game_over_screen:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game_over_screen = False
        
        screen.fill(BLACK)
        
        font_huge = pygame.font.Font(None, 72)
        font_large = pygame.font.Font(None, 48)
        font_med = pygame.font.Font(None, 36)
        
        # Title
        title = font_huge.render("🎉 YOU WIN! 🎉", True, YELLOW)
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, 150))
        screen.blit(title, title_rect)
        
        # Stats
        score_text = font_large.render(f"Final Score: {score}", True, GREEN)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, 280))
        screen.blit(score_text, score_rect)
        
        targets_text = font_med.render(f"Targets Collected: {targets_collected}", True, WHITE)
        targets_rect = targets_text.get_rect(center=(SCREEN_WIDTH//2, 340))
        screen.blit(targets_text, targets_rect)
        
        time_text = font_med.render(f"Time: {int(game_time)} seconds", True, WHITE)
        time_rect = time_text.get_rect(center=(SCREEN_WIDTH//2, 390))
        screen.blit(time_text, time_rect)
        
        # Instructions
        close_text = font_med.render("Close window to exit", True, GRAY)
        close_rect = close_text.get_rect(center=(SCREEN_WIDTH//2, 500))
        screen.blit(close_text, close_rect)
        
        pygame.display.flip()
        clock.tick(30)

# Cleanup
pygame.quit()
print(f"\n🏆 GAME OVER!")
print(f"Final Score: {score}")
print(f"Targets Collected: {targets_collected}")
print(f"Time Played: {int(game_time)}s")
