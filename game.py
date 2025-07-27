# Import required modules from Ursina engine
from ursina import *
from config import *
from ursina.prefabs.first_person_controller import *
from ursina.shaders import lit_with_shadows_shader
from spectator import *
from ursina.camera import *
from random import uniform
from ursina.prefabs.health_bar import HealthBar
# Initialize the main Ursina application instance
app = Ursina()
# Set window to 30% of screen size
window.windowed_size = WINDOW_SIZE
window.update_aspect_ratio() # Maintain proper aspect ratio after resize
HealthBar() # Initialize a health bar prefab
# Create a parent entity for shootable objects
shootables_parent = Entity()
mouse.traverse_target = shootables_parent # Set the parent of the camera to the shootables parent
shader=lit_with_shadows_shader # Use a shader that supports lighting and shadows

class Enemy(Entity):
    """
    A simple enemy class that inherits from Entity. 
    It represents an enemy in the game with a health bar.
    The enemy is initialized with random position.
    """
    def __init__(self, **kwargs):
        super().__init__(parent=shootables_parent, model='cube', scale=(1, 2, 1), origin_y=-.5, position=(random.randint(-10, 10), 0, random.randint(-10, 10)), color=color.light_gray, collider='box',shader=lit_with_shadows_shader, **kwargs)
        self.health_bar = Entity(parent=self, model='cube', color=color.green, position=(0, 1.5, 0), scale=(1.5, 0.1, 0.1), unlit=True, billboard=True) # Create a health bar for the enemy
        self.max_hp = 100
        self.hp = self.max_hp
        
        # Set the health bar to always be bright
        self.health_bar.always_on_top = True  # Render on top of other objects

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

        # Return True if the enemy is dead (HP <= 0)
        return self.hp <= 0

enemies = []
def update():
    """
    Main game loop function called every frame by Ursina.
    Manages enemy spawning to maintain consistent gameplay challenge.
    Ensures exactly 10 enemies are present at all times.
    """
    global enemies
    enemies = [enemy for enemy in enemies if enemy.enabled]
    if len(enemies) < MAX_ENEMIES:
        enemy = Enemy() # Create a new enemy instance
        enemy.health_bar.world_scale = (enemy.hp / enemy.max_hp * 1.5, .1, .1) 
        enemies.append(enemy)

def start_game():
    """
    Transition function from menu state to active gameplay.
    Switches player from spectator mode to first-person controller.
    Removes menu UI elements and initializes game systems.
    """
    global player # Access global player variable
    destroy(b)
    player.disable()
    player = FirstPersonController(model='cube', z=player.z, color=color.clear, origin_y=player.y, speed=PLAYER_SPEED, collider='box', acceleration = 1, walk_speed = 8, run_speed = 10)

# Input handling for shooting and damaging enemies called on mouse click
def input(key):
    if key == 'left mouse down' and hasattr(mouse, 'hovered_entity'): # Check if mouse is hovering over an entity
        if mouse.hovered_entity and hasattr(mouse.hovered_entity, 'hp'): # Ensure hovered entity has hp attribute
            # Use the enemy's take_damage method for proper health management
            enemy_killed = mouse.hovered_entity.take_damage(25)

            if enemy_killed: # Remove entity if health is depleted before destroying
                if mouse.hovered_entity in enemies:
                    enemies.remove(mouse.hovered_entity)
                destroy(mouse.hovered_entity) # Destroy the entity if health is depleted

# Create start game button for menu interface
b = Button(model='quad', scale=0.08, color=color.clear, text='start\ngame', text_size=1, text_color=color.white)
b.on_click = start_game # Assign click handler function


# Create game environment

# Ground plane serves as the main play area
ground = Entity(model='plane', collider='box', scale=(100, 1, 100), texture='grass', texture_scale=(4,4))
# Create a spectator camera for initial game state
player = Spectator(model='cube', z=-10, color=color.clear, origin_y=-0.5, speed=1, collider='box')
player.collider = BoxCollider(player, Vec3(0,1,0), Vec3(1,2,1)) # Define custom collision box for player
# Set up lighting system
sun = DirectionalLight()
sun.look_at(Vec3(1,-1,-1))
# Create sky system for visual atmosphere
Sky(color=color.light_gray, texture='sky_sunset')
# Start the main application loop
# This begins the game execution and handles all updates, rendering, and input
app.run()