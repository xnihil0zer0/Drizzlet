import sys
import pygame
import drizzlet

# Direct imports for reachability wiring
try:
    import drizzlet.math.quaternion
    import drizzlet.math.viscoelastic
    import drizzlet.math.prng
except ImportError:
    pass

try:
    import drizzlet.physics.cbf
    import drizzlet.physics.pd_joint
    import drizzlet.physics.verlet
except ImportError:
    pass

try:
    import drizzlet.world.streamer
    import drizzlet.world.validation
except ImportError:
    pass

try:
    import drizzlet.physiology.morphology
    import drizzlet.physiology.genome
except ImportError:
    pass

def main():
    # Initialize Pygame
    pygame.init()
    
    # Constants
    SCREEN_WIDTH = 800
    SCREEN_HEIGHT = 600
    FPS = 60
    
    # Setup the screen
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("My Pygame Game")
    
    # Clock to control frame rate
    clock = pygame.time.Clock()
    
    # Player state (as an example)
    player_pos = pygame.Vector2(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
    player_speed = 300  # pixels per second
    player_radius = 20
    
    running = True
    while running:
        # Calculate delta time (dt) in seconds
        dt = clock.tick(FPS) / 1000.0
        
        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    
        # Input handling for player movement (WASD or Arrow Keys)
        keys = pygame.key.get_pressed()
        move_dir = pygame.Vector2(0, 0)
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_dir.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_dir.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_dir.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_dir.x += 1
            
        if move_dir.length_squared() > 0:
            move_dir = move_dir.normalize()
            player_pos += move_dir * player_speed * dt
            
        # Keep player within screen boundaries
        player_pos.x = max(player_radius, min(SCREEN_WIDTH - player_radius, player_pos.x))
        player_pos.y = max(player_radius, min(SCREEN_HEIGHT - player_radius, player_pos.y))
        
        # Drawing
        screen.fill((30, 30, 40))  # Sleek dark background
        
        # Draw player (a nice blue circle)
        pygame.draw.circle(screen, (0, 150, 255), (int(player_pos.x), int(player_pos.y)), player_radius)
        
        # Update the display
        pygame.display.flip()
        
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
