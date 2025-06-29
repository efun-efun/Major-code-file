from ursina import *
from ursina.prefabs.first_person_controller import *
from spectator import *
from ursina.camera import *
app = Ursina()
player = None

def start_game():
    global player
    destroy(b)
    destroy(player)
    player = FirstPersonController(model='cube', z=-10, color=color.orange, origin_y=-.5, speed=8, collider='box', max_speed = 10, acceleration = 1, walk_speed = 8, run_speed = 10)


b = Button(model='quad', scale=0.08, color=color.clear, text='start\ngame', text_size=1, text_color=color.white)
b.on_click = start_game


window.windowed_size = 0.3
window.update_aspect_ratio()
ground = Entity(model='plane', collider='box', scale=64, texture='grass', texture_scale=(4,4))
player = Spectator(model='cube', z=-10, color=color.orange, origin_y=-.5, speed=1, collider='box', max_speed = 8, acceleration = 0.1, walk_speed = 8, run_speed = 10)
player.collider = BoxCollider(player, Vec3(0,1,0), Vec3(1,2,1))
camera = Camera()
sun = DirectionalLight()
sun.look_at(Vec3(1,-1,-1))
Sky(color=color.light_gray, texture='sky_sunset')
app.run()