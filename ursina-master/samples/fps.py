from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from ursina.shaders import lit_with_shadows_shader

app = Ursina()

window.windowed_size = 0.3
window.update_aspect_ratio()


Entity.default_shader = lit_with_shadows_shader

ground = Entity(model='plane', collider='box', scale=64, texture='grass', texture_scale=(4,4))

editor_camera = EditorCamera(enabled=False, ignore_paused=True)
player = FirstPersonController(model='cube', z=-10, color=color.orange, origin_y=-.5, speed=1, collider='box', max_speed = 8, acceleration = 0.1, walk_speed = 8, run_speed = 10)
player.collider = BoxCollider(player, Vec3(0,1,0), Vec3(1,2,1))

class AnimatedGun(Entity):
    def __init__(self):
        super().__init__(
            model=load_model('pewpew'),
            parent=camera,
            position=(-2,-0.4,1.5),
            rotation=(0,270,0),
            scale=0.3,
            origin_z=10
        )
        
        # Animation states
        self.is_shooting = False
        self.is_reloading = False
        self.on_cooldown = False
        self.current_ammo = 6  # Example ammo count
        self.max_ammo = 6
        
        # Animation timings
        self.shoot_duration = 0.2
        self.reload_duration = 1
        
        # Create muzzle flash
        self.muzzle_flash = Entity(
            parent=self,
            position=(-2,-0.4,1.5),
            world_scale=.5,
            model='quad',
            color=color.yellow,
            enabled=False
        )
        
        # Store original position for recoil reset
        self.original_position = self.position
        
    def shoot(self):
        if not self.on_cooldown and not self.is_reloading and self.current_ammo > 0:
            self.is_shooting = True
            self.on_cooldown = True
            self.current_ammo -= 1
            
            # Play shoot animation
            # Replace these animations with your model's animation triggers
            self.animate_position(
                self.position + Vec3(0,0,-.1),
                duration=self.shoot_duration/2,
                curve=curve.linear
            )
            self.animate_position(
                self.original_position,
                duration=self.shoot_duration/2,
                delay=self.shoot_duration/2,
                curve=curve.linear
            )
            
            # Enable muzzle flash
            self.muzzle_flash.enabled = True
            invoke(self.muzzle_flash.disable, delay=.05)
            
            # Play sound effect
            from ursina.prefabs.ursfx import ursfx
            ursfx([(0.0, 0.0), (0.1, 0.9), (0.15, 0.75), (0.3, 0.14), (0.6, 0.0)], 
                  volume=0.5, wave='noise', pitch=random.uniform(-13,-12), 
                  pitch_change=-12, speed=3.0)
            
            # Reset states after animation
            invoke(setattr, self, 'is_shooting', False, delay=self.shoot_duration)
            invoke(setattr, self, 'on_cooldown', False, delay=self.shoot_duration)
            

            return True
        return False
    
    def reload(self):
        if not self.is_reloading and not self.is_shooting and self.current_ammo < self.max_ammo:
            self.is_reloading = True
            
            # Play reload animation
            # Replace these animations with your model's animation triggers
            self.animate_rotation_y(self.rotation_y + 360, duration=self.reload_duration)
            
            # Reset states and refill ammo after animation
            def finish_reload():
                self.is_reloading = False
                self.current_ammo = self.max_ammo
            
            invoke(finish_reload, delay=self.reload_duration)
            return True
        return False

# Create gun instance
gun = AnimatedGun()

shootables_parent = Entity()
mouse.traverse_target = shootables_parent



# Add your existing enemy spawning code here
for i in range(16):
    Entity(model='cube', origin_y=-0.2, scale=2, texture='brick', texture_scale=(1,2),
        x=random.uniform(-8,8),
        z=random.uniform(-8,8) + 8,
        collider='box',
        scale_y = random.uniform(2,3),
        color=color.hsv(0, 0, random.uniform(.9, 1))
        )

# Rest of your enemy class and game setup code remains the same
from ursina.prefabs.health_bar import HealthBar

class Enemy(Entity):
    def __init__(self, **kwargs):
        super().__init__(parent=shootables_parent, model='cube', scale_y=2, origin_y=-.5, origin_x=random.randint(-10, 10), color=color.light_gray, collider='box', **kwargs)
        self.health_bar = Entity(parent=self, y=1.2, model='cube', color=color.red, world_scale=(1.5,.1,.1))
        self.max_hp = 100
        self.hp = self.max_hp

    # Rest of your Enemy class implementation...

for i in range(1):
    Enemy()

def update():

    if held_keys['w'] or held_keys['a'] or held_keys['s'] or held_keys['d'] and player.speed <= player.max_speed :
        player.speed += player.speed*player.acceleration
    else:
        player.speed -= player.speed*player.acceleration

    if held_keys['left mouse']:
        if gun.shoot():  # Returns True if shot was fired
            if mouse.hovered_entity and hasattr(mouse.hovered_entity, 'hp'):
                mouse.hovered_entity.hp -= 10
                mouse.hovered_entity.blink(color.red)
                if mouse.hovered_entity.hp == 0:
                    mouse.hovered_entity.enabled = False
    
    if held_keys['r']:  # Reload when R is pressed
        gun.reload()

    if held_keys['shift']:
        player.max_speed = 16

    

    else: player.max_speed = 8

# Your existing pause handling code
def pause_input(key):
    if key == 'tab':
        editor_camera.enabled = not editor_camera.enabled
        player.visible_self = editor_camera.enabled
        player.cursor.enabled = not editor_camera.enabled
        gun.enabled = not editor_camera.enabled
        mouse.locked = not editor_camera.enabled
        editor_camera.position = player.position
        application.paused = editor_camera.enabled

pause_handler = Entity(ignore_paused=True, input=pause_input)

sun = DirectionalLight()
sun.look_at(Vec3(1,-1,-1))
Sky()

app.run()