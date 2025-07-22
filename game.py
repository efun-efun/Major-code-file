from ursina import *
from ursina.prefabs.first_person_controller import *
from spectator import *
from ursina.camera import *
from random import uniform
from ursina.prefabs.health_bar import HealthBar
app = Ursina()
window.windowed_size = 0.3
window.update_aspect_ratio()
HealthBar()
shootables_parent = Entity()
mouse.traverse_target = shootables_parent

class Enemy(Entity):
    def __init__(self, **kwargs):
        super().__init__(parent=shootables_parent, model='cube', scale_y=2, origin_y=-.5, origin_x=random.randint(-10, 10), origin_z=random.randint(-10, 10), color=color.light_gray, collider='box', **kwargs)
        self.health_bar = Entity(parent=self, y=1.2, model='cube', color=color.red, world_scale=(1.5,.1,.1))
        self.max_hp = 100
        self.hp = self.max_hp

enemies = []
def update():
    global enemies
    if len(enemies) < 10:
        enemy = Enemy()
        enemies.append(enemy)

def start_game():
    global player
    destroy(b)
    player.disable()
    player = FirstPersonController(model='cube', z=player.z, color=color.clear, origin_y=player.y, speed=8, collider='box', acceleration = 1, walk_speed = 8, run_speed = 10)


b = Button(model='quad', scale=0.08, color=color.clear, text='start\ngame', text_size=1, text_color=color.white)
b.on_click = start_game



ground = Entity(model='plane', collider='box', scale=(100, 1, 100), texture='grass', texture_scale=(4,4))
player = Spectator(model='cube', z=-10, color=color.clear, origin_y=-0.5, speed=1, collider='box')
player.collider = BoxCollider(player, Vec3(0,1,0), Vec3(1,2,1))
sun = DirectionalLight()
sun.look_at(Vec3(1,-1,-1))
Sky(color=color.light_gray, texture='sky_sunset')
app.run()