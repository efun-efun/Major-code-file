# Import required modules from Ursina engine
from ursina import *
from config import *
from ursina.prefabs.first_person_controller import *
from ursina.shaders import lit_with_shadows_shader
from spectator import *
from ursina.camera import *
from random import uniform
from ursina.prefabs.health_bar import HealthBar
import math

# Initialize the main Ursina application instance
app = Ursina()
# Set window to 30% of screen size
window.windowed_size = WINDOW_SIZE
window.update_aspect_ratio() # Maintain proper aspect ratio after resize
player_hb = HealthBar() # Initialize a health bar prefab
player_hb.value = 100 # Set initial health value

# Initialize stamina system
player_stamina = HealthBar(show_text=False) # Create stamina bar without text
player_stamina.value = 100  # Start with full stamina
player_stamina.bar.color = color.green  # Make stamina bar blue
player_stamina.bar.position = (0, -2)  # Position it below health bar
player_stamina.text_entity.text = 'Stamina'  # Label the stamina bar

# Stamina system variables
max_stamina = 100
current_stamina = max_stamina
stamina_drain_rate = 30  # Stamina lost per second while sprinting
stamina_regen_rate = 20  # Stamina gained per second while not sprinting
stamina_regen_delay = 1.0  # Delay before stamina starts regenerating after sprinting
stamina_regen_timer = 0.0  # Timer to track regen delay
can_sprint = True  # Whether player can currently sprint

#wall model parameters
wall_height = 10
wall_thickness = 2
ground_size = 100

MAX_ENEMIES = 10  # Maximum number of enemies allowed simultaneously

game_state = 'menu'  # Start in menu state
death_text = None    # Store reference to death text

# Create a parent entity for shootable objects
shootables_parent = Entity()
mouse.traverse_target = shootables_parent # Set the parent of the camera to the shootables parent
shader=lit_with_shadows_shader # Use a shader that supports lighting and shadows

class Enemy(Entity):
    """
    Advanced enemy class with AI behavior system.
    Features multiple AI states: patrol, chase, attack, and flee.
    Enemies can detect the player, navigate around obstacles, and engage in combat.
    """
    global player_hb
    def __init__(self, **kwargs):
        super().__init__(
            parent=shootables_parent, 
            model='cube', 
            scale=(1, 2, 1), 
            origin_y=-.5, 
            position=(random.randint(-30, 30), 0, random.randint(-30, 30)), 
            color=color.light_gray, 
            collider='box',
            shader=lit_with_shadows_shader, 
            **kwargs
        )
        
        # Create health bar for the enemy
        self.health_bar = Entity(
            parent=self, 
            model='cube', 
            color=color.green, 
            position=(0, 1.5, 0), 
            scale=(1.5, 0.1, 0.1), 
            unlit=True, 
            billboard=True
        )
        
        # Health system
        self.max_hp = 100
        self.hp = self.max_hp
        self.health_bar.always_on_top = True
        
        # AI System Variables
        self.ai_state = "patrol"  # Current AI state: patrol, chase, attack, flee
        self.detection_range = 20  # Distance at which enemy detects player
        self.attack_range = 2     # Distance at which enemy attacks player
        self.flee_threshold = 30  # HP below which enemy flees
        self.movement_speed = 5   # Base movement speed
        self.last_known_player_pos = None  # Track player's last known position
        
        # Collision system
        self.ground_level = 0  # Y position for ground level
        self.collision_buffer = 0.5  # Buffer distance from walls

        # Patrol system
        self.patrol_points = self.generate_patrol_points()  # Generate random patrol route
        self.current_patrol_index = 0  # Current patrol point target
        self.patrol_wait_time = 0  # Time to wait at patrol points
        
        # Attack system: Start with 1 second cooldown
        self.attack_cooldown = 1.0  # Start with 1 second cooldown before first attack
        self.attack_damage = 15   # Damage dealt to player
        
        # Visual indicators for AI state
        self.state_indicator = Entity(
            parent=self,
            model='cube',
            scale=(0.2, 0.2, 0.2),
            position=(0, 2.2, 0),
            color=color.blue,  # Blue = patrol
            unlit=True
        )

    def check_wall_collision(self, new_position):
        """
        Check if the new position would cause collision with walls.
        Returns True if collision would occur, False otherwise.
        """
        # Get wall boundaries (accounting for enemy size and buffer)
        wall_buffer = self.collision_buffer + 0.5  # Half of enemy width
        
        # Ground boundaries (100x100 ground with walls at edges)
        min_x = -ground_size/2 + wall_buffer
        max_x = ground_size/2 - wall_buffer
        min_z = -ground_size/2 + wall_buffer
        max_z = ground_size/2 - wall_buffer
        
        # Check if new position is outside boundaries
        if (new_position.x < min_x or new_position.x > max_x or
            new_position.z < min_z or new_position.z > max_z):
            return True
        
        return False

    def apply_ground_collision(self):
        """
        Ensure enemy stays on the ground level.
        Prevents enemies from falling through the floor.
        """
        if self.y < self.ground_level:
            self.y = self.ground_level

    def move_with_collision(self, direction, speed):
        """
        Move the enemy while checking for collisions.
        Prevents movement if it would cause collision with walls.
        """
        # Calculate new position
        movement = direction * speed * time.dt
        new_position = self.position + movement
        
        # Check for wall collision
        if not self.check_wall_collision(new_position):
            # Safe to move
            self.position = new_position
        else:
            # Try moving in individual axes to allow sliding along walls
            # Try X movement only
            new_pos_x = Vec3(self.position.x + movement.x, self.position.y, self.position.z)
            if not self.check_wall_collision(new_pos_x):
                self.position = new_pos_x
            # Try Z movement only
            else:
                new_pos_z = Vec3(self.position.x, self.position.y, self.position.z + movement.z)
                if not self.check_wall_collision(new_pos_z):
                    self.position = new_pos_z
        
        # Always apply ground collision
        self.apply_ground_collision()

    def generate_patrol_points(self):
        """
        Generate 3-5 random patrol points around the enemy's spawn location.
        Creates a patrol route for the enemy to follow when not engaging player.
        Ensures patrol points are within wall boundaries.
        """
        num_points = random.randint(3, 5)
        points = []
        base_x, base_z = self.x, self.z
        
        # Define safe patrol area (within walls)
        safe_margin = 5
        min_coord = -ground_size/2 + safe_margin
        max_coord = ground_size/2 - safe_margin
        
        for i in range(num_points):
            # Generate points in a circle around spawn point
            angle = (i / num_points) * 2 * math.pi
            radius = random.uniform(3, 40)
            patrol_x = base_x + math.cos(angle) * radius
            patrol_z = base_z + math.sin(angle) * radius
            
            # Keep patrol points within safe boundaries
            patrol_x = max(min_coord, min(max_coord, patrol_x))
            patrol_z = max(min_coord, min(max_coord, patrol_z))
            
            points.append(Vec3(patrol_x, self.ground_level, patrol_z))
        
        return points

    def get_distance_to_player(self):
        """
        Calculate distance between enemy and player.
        Returns float distance or None if player doesn't exist.
        """
        if hasattr(window, 'player') and window.player:
            return distance(self, window.player)
        return float('inf')

    def can_see_player(self):
        """
        Check if enemy has line of sight to player.
        Uses raycast to detect obstacles between enemy and player.
        """
        if not hasattr(window, 'player') or not window.player:
            return False
            
        player_distance = self.get_distance_to_player()
        if player_distance > self.detection_range:
            return False
            
        # Simple line of sight check (can be enhanced with raycast)
        # For now, assume clear sight within detection range
        return True

    def update_ai_state(self):
        """
        Main AI state machine controller.
        Determines appropriate behavior based on current conditions.
        """
        player_distance = self.get_distance_to_player()
        
        # Check if enemy should flee (low health)
        if self.hp < self.flee_threshold:
            self.ai_state = "flee"
            self.state_indicator.color = color.magenta  # Magenta = fleeing
            
        # Check if player is in attack range
        elif player_distance <= self.attack_range and self.can_see_player():
            self.ai_state = "attack"
            self.state_indicator.color = color.red  # Red = attacking
            
        # Check if player is in detection range
        elif player_distance <= self.detection_range and self.can_see_player():
            self.ai_state = "chase"
            self.state_indicator.color = color.orange  # Orange = chasing
            self.last_known_player_pos = window.player.position
            
        # Default to patrol behavior
        else:
            self.ai_state = "patrol"
            self.state_indicator.color = color.blue  # Blue = patrolling

    def patrol_behavior(self):
        """
        Patrol AI behavior - move between predetermined patrol points.
        Enemy follows a route and waits briefly at each point.
        """
        if not self.patrol_points:
            return
            
        target_point = self.patrol_points[self.current_patrol_index]
        distance_to_target = distance(self.position, target_point)
        
        # If close to patrol point, wait then move to next point
        if distance_to_target < 1:
            self.patrol_wait_time -= time.dt
            if self.patrol_wait_time <= 0:
                self.current_patrol_index = (self.current_patrol_index + 1) % len(self.patrol_points)
                self.patrol_wait_time = random.uniform(1, 3)  # Wait 1-3 seconds
        else:
            # Move toward current patrol point with collision checking
            direction = (target_point - self.position).normalized()
            self.move_with_collision(direction, self.movement_speed * 0.5)  # Slower patrol speed

    def chase_behavior(self):
        """
        Chase AI behavior - pursue the player.
        Enemy moves toward player's last known position.
        """
        if not hasattr(window, 'player') or not window.player:
            return
            
        target_pos = Vec3(window.player.position.x, 0, window.player.position.z)
        direction = (target_pos - self.position).normalized()
        
        # Move toward player at full speed with collision checking
        self.move_with_collision(direction, self.movement_speed)
        
        # Face the player
        self.look_at(target_pos)

    def attack_behavior(self):
        """
        Attack AI behavior - damage player when in range.
        Enemy attacks periodically with visual feedback.
        """
        # Always decrement attack cooldown
        if self.attack_cooldown > 0:
            self.attack_cooldown -= time.dt
            return  # Don't attack while on cooldown
            
        if not hasattr(window, 'player') or not window.player:
            return
            
        # Attack the player
        self.attack_cooldown = 2.0  # Reset to 2 second cooldown between attacks
        
        # Visual attack feedback - briefly change color
        self.color = color.yellow
        invoke(setattr, self, 'color', color.light_gray, delay=0.2)
        
        # Damage player (if player has health system)
        if hasattr(window.player, 'take_damage'):
            window.player.take_damage(self.attack_damage)
        
        print(f"Enemy attacks player for {self.attack_damage} damage!")
        player_hb.value -= self.attack_damage  # Reduce player health bar

    def flee_behavior(self):
        """
        Flee AI behavior - run away from player.
        Enemy moves in opposite direction from player at high speed.
        """
        if not hasattr(window, 'player') or not window.player:
            return
            
        # Move away from player with collision checking
        direction = (self.position - window.player.position).normalized()
        self.move_with_collision(direction, self.movement_speed * 1.5)  # Faster flee speed
        
        # Face away from player
        self.look_at(self.position + direction)

    def update(self):
        """
        Main enemy update function called every frame.
        Handles AI state management and behavior execution.
        """
        # Update AI state based on current conditions
        self.update_ai_state()
        
        # Execute behavior based on current AI state
        if self.ai_state == "patrol":
            self.patrol_behavior()
        elif self.ai_state == "chase":
            self.chase_behavior()
        elif self.ai_state == "attack":
            self.attack_behavior()
        elif self.ai_state == "flee":
            self.flee_behavior()

    def take_damage(self, damage):
        """
        Apply damage to enemy and update health bar visualization.
        Returns True if enemy is killed, False otherwise.
        """
        self.hp -= damage
        # Update health bar scale based on remaining HP percentage  
        health_percentage = max(0, self.hp / self.max_hp)
        self.health_bar.scale_x = health_percentage

        # Change health bar color based on remaining health
        if health_percentage > 0.6:
            self.health_bar.color = color.green
        elif health_percentage > 0.3:
            self.health_bar.color = color.yellow
        else:
            self.health_bar.color = color.red

        # Brief damage feedback - flash red
        original_color = self.color
        self.color = color.red
        invoke(setattr, self, 'color', original_color, delay=0.1)

        # Return True if the enemy is dead (HP <= 0)
        return self.hp <= 0
        
def update_stamina():
    """
    Update stamina system based on player movement state.
    Handles stamina drain while sprinting and regeneration when not sprinting.
    """
    global current_stamina, stamina_regen_timer, can_sprint, player_stamina
    
    if not hasattr(window, 'player') or not window.player:
        return
    
    is_sprinting = held_keys['shift'] and can_sprint
    is_moving = any([held_keys['w'], held_keys['a'], held_keys['s'], held_keys['d']])
    
    if is_sprinting and is_moving:
        # Player is sprinting - drain stamina
        current_stamina -= stamina_drain_rate * time.dt
        current_stamina = max(0, current_stamina)  # Don't go below 0
        stamina_regen_timer = stamina_regen_delay  # Reset regen timer
        
        # If stamina is depleted, disable sprinting
        if current_stamina <= 0:
            can_sprint = False
    else:
        # Player is not sprinting - regenerate stamina after delay
        if stamina_regen_timer > 0:
            stamina_regen_timer -= time.dt
        else:
            # Regenerate stamina
            current_stamina += stamina_regen_rate * time.dt
            current_stamina = min(max_stamina, current_stamina)  # Don't exceed max
            
            # Re-enable sprinting when stamina is above 25%
            if current_stamina >= max_stamina * 0.25:
                can_sprint = True
    
    # Update stamina bar visual
    player_stamina.value = current_stamina
    
    # Change stamina bar color based on stamina level
    if current_stamina > max_stamina * 0.6:
        player_stamina.bar.color = color.green
    elif current_stamina > max_stamina * 0.3:
        player_stamina.bar.color = color.yellow
    else:
        player_stamina.bar.color = color.red

enemies = []
def player_death():
    """
    Handle player death scenario.
    Disables player controls and displays game over message.
    """
    global player, game_state, death_text
    
    game_state = 'dead'
    
    # Disable the player
    if hasattr(window, 'player') and window.player:
        window.player.disable()
        # Optional: make player invisible or move them
        window.player.color = color.clear
    
    # Create death text and store reference globally
    death_text = Text(
        text='You Died\nPress "R" To Restart', 
        origin=(0,0), 
        scale=3, 
        color=color.red, 
        background=True
    )

def update():
    """
    Main game loop function called every frame by Ursina.
    Manages enemy spawning and game state transitions.
    """
    global enemies, game_state, MAX_ENEMIES
    
    if MAX_ENEMIES < 50:  # Cap maximum enemies to prevent overflow
        MAX_ENEMIES += 0.01

    # Only check for death when playing
    if game_state == 'playing':
        if player_hb.value <= 0:
            player_death()
            return  # Exit early, don't continue with game logic
        
        # Normal game logic only when playing
        enemies = [enemy for enemy in enemies if enemy.enabled]
        if len(enemies) < MAX_ENEMIES:
            enemy = Enemy()
            enemies.append(enemy)
        
        update_sprint()
        update_stamina()  # Update stamina system

def start_game():
    """
    Transition function from menu state to active gameplay.
    """
    global player, game_state
    destroy(menu_txt)  # Remove menu text
    destroy(b)  # Remove start button
    player.disable()
    
    player = FirstPersonController(
        model='cube', 
        z=player.z, 
        color=color.clear, 
        origin_y=player.y, 
        speed=PLAYER_SPEED, 
        collider='box', 
        acceleration=1, 
        walk_speed=8, 
        run_speed=10
    )
    
    game_state = 'playing'
    window.player = player

def restart_game():
    """
    Restart the game by reloading the application.
    Resets all game state and entities to initial conditions.
    """
    global enemies, player, player_hb, player_stamina, current_stamina, can_sprint, stamina_regen_timer, game_state, death_text, MAX_ENEMIES
    
    MAX_ENEMIES = 10  # Reset max enemies
    
    # Reset stamina system
    current_stamina = max_stamina
    can_sprint = True
    stamina_regen_timer = 0.0
    player_stamina.value = current_stamina
    player_stamina.bar.color = color.blue
    
    # Clean up death text
    if death_text:
        destroy(death_text)
        death_text = None
    
    # Clear all enemies
    for enemy in enemies:
        destroy(enemy)
    enemies.clear()
    
    # Reset player health
    player_hb.value = 100
    
    # Recreate the player
    if hasattr(window, 'player') and window.player:
        old_pos = window.player.position
        destroy(window.player)
    else:
        old_pos = Vec3(0, 0, -10)
    
    player = FirstPersonController(
        model='cube', 
        position=old_pos,
        color=color.clear, 
        origin_y=-0.5, 
        speed=PLAYER_SPEED, 
        collider='box', 
        acceleration=1, 
        walk_speed=8, 
        run_speed=10
    )
    
    # Make player accessible to enemies
    window.player = player
    
    # Set game state back to playing
    game_state = 'playing'

# Sprint functionality
def update_sprint():
    if hasattr(window, 'player') and window.player:
        if held_keys['shift'] and can_sprint and current_stamina > 0:
            window.player.speed = 15  # Sprint speed
        else:
            window.player.speed = 8   # Normal walk speed

# Input handling for shooting and damaging enemies called on mouse click
def input(key):
    """
    Handle player input events for game interactions.
    Processes mouse clicks for shooting and restart functionality.
    """
    global game_state
    
    # Handle restart when dead
    if key == 'r' and game_state == 'dead':
        restart_game()
        return
    
    # Handle shooting only when playing
    if key == 'left mouse down' and game_state == 'playing':
        if hasattr(mouse, 'hovered_entity') and mouse.hovered_entity:
            if hasattr(mouse.hovered_entity, 'hp') and hasattr(mouse.hovered_entity, 'ai_state'):
                if mouse.hovered_entity.ai_state == 'chase' or mouse.hovered_entity.ai_state == 'attack' or mouse.hovered_entity.ai_state == 'flee':
                    # Use the enemy's take_damage method
                    enemy_killed = mouse.hovered_entity.take_damage(25)
                    if enemy_killed:
                        player_hb.value += 10
                        if mouse.hovered_entity in enemies:
                            enemies.remove(mouse.hovered_entity)
                        destroy(mouse.hovered_entity)

# Create start game button for menu interface
b = Button(model='quad', scale=0.08, color=color.black, text='start\ngame', text_size=1, text_color=color.white)
menu_txt = Text(text='Welcome to the Game!\nUse WASD to move, shift to sprint if you have stamina (top left), mouse to look around.\nLeft click to shoot enemies.\nYou will only be able to attack enemies with the orange or purple marker above them.\nEnemies will chase you with the orange marker and will otherwise patrol if not in range.', origin=(0,0), scale=1, y=0.3, background=True)
b.on_click = start_game # Assign click handler function

# Create game environment

# Ground plane serves as the main play area
ground = Entity(model='plane', collider='box', scale=(100, 1, 100), texture='grass', texture_scale=(4,4))

# Create boundary walls around the play area
north_wall = Entity(model='cube', collider='box', scale=(ground_size + wall_thickness, wall_height, wall_thickness), position=(0, wall_height/2, ground_size/2 + wall_thickness/2), texture='brick', texture_scale=(8, 4))
south_wall = Entity(model='cube', collider='box', scale=(ground_size + wall_thickness, wall_height, wall_thickness), position=(0, wall_height/2, -ground_size/2 - wall_thickness/2), texture='brick', texture_scale=(8, 4))
east_wall = Entity(model='cube', collider='box', scale=(wall_thickness, wall_height, ground_size), position=(ground_size/2 + wall_thickness/2, wall_height/2, 0), texture='brick', texture_scale=(8, 4))
west_wall = Entity(model='cube', collider='box', scale=(wall_thickness, wall_height, ground_size), position=(-ground_size/2 - wall_thickness/2, wall_height/2, 0), texture='brick', texture_scale=(8, 4))
# Create a spectator camera for initial game state
player = Spectator(model='cube', z=-43, color=color.clear, origin_y=-0.5, speed=1, collider='box')
player.collider = BoxCollider(player, Vec3(0,1,0), Vec3(1,2,1)) # Define custom collision box for player

# Set up lighting system
sun = DirectionalLight()
sun.look_at(Vec3(1,-1,-1))
# Create sky system for visual atmosphere
Sky(color=color.light_gray, texture='sky_sunset')

# Start the main application loop
# This begins the game execution and handles all updates, rendering, and input
app.run()