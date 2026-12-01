"""Luxor com salto na direção da cabeça e reflexão borrada no chão."""

import time
from pathlib import Path
from typing import Any

import wgpu
from cena_grafos import graphics_math as gm
from cena_grafos.algorithm import Algorithm
from cena_grafos.camera3d import Camera3D
from cena_grafos.framebuffer import Framebuffer
from cena_grafos.luxor.luxor import Luxor
from cena_grafos.node import Node
from cena_grafos.phongmaterial import PhongMaterial
from cena_grafos.pipeline import Pipeline
from cena_grafos.pointlight import PointLight
from cena_grafos.quad import Quad
from cena_grafos.sampler import Sampler
from cena_grafos.scene import Scene
from cena_grafos.shader import Shader
from cena_grafos.texture import Texture
from cena_grafos.textureset import TextureSet
from cena_grafos.transform import Transform
from rendercanvas.glfw import RenderCanvas, loop

PROJECT_DIR = Path(__file__).resolve().parent
SHADER_DIR = PROJECT_DIR / "cena_grafos"
BACKGROUND = (0.12, 0.15, 0.20, 1.0)

canvas: RenderCanvas
context: Any
device: wgpu.GPUDevice
algorithm: Algorithm
camera: Camera3D
scene: Scene
floor_scene: Scene
root: Node
luxor: Luxor
lamp_shader: Shader
floor_shader: Shader
normal_pipeline: Pipeline
mirror_pipeline: Pipeline
reflection: Texture
reflection_set: TextureSet
depth_texture: wgpu.GPUTexture | None = None
last_time: float


def create_scene(target_format: str) -> None:
    """Prepara luminária, chão, luz e os dois shaders."""
    global scene, floor_scene, root, luxor, lamp_shader, floor_shader
    global normal_pipeline, mirror_pipeline, reflection, reflection_set

    light = PointLight(40.0, 90.0, 60.0, space="local")
    light.set_ambient(0.22, 0.22, 0.22)
    light.set_diffuse(0.78, 0.78, 0.78)
    light.set_specular(1.0, 1.0, 1.0)

    lamp_shader = Shader(
        device, str(SHADER_DIR / "luxor_lit.wgsl"), light=light, space="world",
    )
    lamp_shader.set_vertex_buffers([
        {"array_stride": 12, "step_mode": "vertex",
         "attributes": [{"format": "float32x3", "offset": 0, "var_name": "coord"}]},
        {"array_stride": 12, "step_mode": "vertex",
         "attributes": [{"format": "float32x3", "offset": 0, "var_name": "normal"}]},
    ])
    lamp_shader.set_value("clip_plane", gm.vec4(0.0, 0.0, 0.0, 1.0))
    normal_pipeline = Pipeline(
        lamp_shader, target_format, primitive={"cull_mode": "back"},
    )
    mirror_pipeline = Pipeline(
        lamp_shader, target_format,
        primitive={"cull_mode": "back", "front_face": "cw"},
    )

    luxor = Luxor(device)
    for material in luxor.get_materials():
        lamp_shader.add_material(material)
    root = Node(normal_pipeline, nodes=[luxor.get_node()])
    light.set_reference(root)
    scene = Scene(root)
    scene.add_engine(luxor.get_engine())

    floor_shader = Shader(
        device, str(SHADER_DIR / "reflection_floor.wgsl"),
        light=light, space="world",
    )
    floor_shader.set_vertex_buffers([
        {"array_stride": 8, "step_mode": "vertex",
         "attributes": [{"format": "float32x2", "offset": 0, "var_name": "coord"}]},
        {"array_stride": 8, "step_mode": "vertex",
         "attributes": [{"format": "float32x2", "offset": 0, "var_name": "texcoord"}]},
    ])
    floor_shader.set_value("blur_radius", 8.0)
    floor_material = PhongMaterial(0.26, 0.31, 0.37, opacity=0.48)
    floor_shader.add_material(floor_material)

    reflection = Texture(
        device, "reflection_texture", None,
        width=1, height=1, format=target_format,
    )
    reflection_sampler = Sampler(
        device, "reflection_sampler",
        address_mode_u="clamp-to-edge", address_mode_v="clamp-to-edge",
    )
    reflection_set = TextureSet([reflection, reflection_sampler])
    floor_shader.add_texture_set(reflection_set)
    floor_pipeline = Pipeline(
        floor_shader, target_format, primitive={"cull_mode": "none"},
    )
    floor_transform = Transform()
    floor_transform.translate(-120.0, 0.0, -120.0)
    floor_transform.rotate(90.0, 1.0, 0.0, 0.0)
    floor_transform.scale(240.0, 240.0, 1.0)
    floor_node = Node(
        floor_pipeline, floor_transform,
        [floor_material, reflection_set], [Quad(device)],
    )
    floor_scene = Scene(floor_node)


def ensure_size(size: tuple[int, int]) -> None:
    """Recria textura de reflexão e profundidade só quando necessário."""
    global depth_texture

    width, height = size
    if (reflection.get_width(), reflection.get_height()) != size:
        reflection.resize(width, height)
        floor_shader.add_texture_set(reflection_set)
    if (depth_texture is not None
            and (depth_texture.width, depth_texture.height) == size):
        return
    if depth_texture is not None:
        depth_texture.destroy()
    depth_texture = device.create_texture(
        size=(width, height, 1), format="depth24plus",
        usage=wgpu.TextureUsage.RENDER_ATTACHMENT,
    )


def make_framebuffer(
    color_view: wgpu.GPUTextureView, clear: bool,
) -> Framebuffer:
    """Monta os anexos com limpeza ou carregamento da passada anterior."""
    color_attachment = {
        "view": color_view,
        "load_op": "clear" if clear else "load",
        "store_op": "store",
    }
    depth_attachment = {
        "view": depth_texture.create_view(),
        "depth_load_op": "clear" if clear else "load",
        "depth_store_op": "store",
    }
    if clear:
        color_attachment["clear_value"] = BACKGROUND
        depth_attachment["depth_clear_value"] = 1.0
    return Framebuffer([color_attachment], depth_attachment)


def draw() -> None:
    """Atualiza uma vez e desenha reflexo, luminária e chão."""
    global last_time

    now = time.perf_counter()
    dt = min(now - last_time, 0.10)
    last_time = now
    scene.update(dt)

    target = context.get_current_texture()
    ensure_size((target.width, target.height))
    reflection_fb = make_framebuffer(reflection.resource, clear=True)
    window_fb = make_framebuffer(target.create_view(), clear=True)
    floor_fb = make_framebuffer(target.create_view(), clear=False)

    mirror = Transform()
    mirror.scale(1.0, -1.0, 1.0)
    root.set_pipeline(mirror_pipeline)
    root.set_transform(mirror)
    lamp_shader.set_value("clip_plane", gm.vec4(0.0, -1.0, 0.0, 0.0))
    algorithm.render_pass(reflection_fb, scene, camera)

    root.set_transform(None)
    root.set_pipeline(normal_pipeline)
    lamp_shader.set_value("clip_plane", gm.vec4(0.0, 0.0, 0.0, 1.0))
    algorithm.render_pass(window_fb, scene, camera)
    algorithm.render_pass(floor_fb, floor_scene, camera)


def on_key(event: Any) -> None:
    """Aciona as poses e saltos com as teclas da Aula 23."""
    key = event["key"]
    shift = "Shift" in event.get("modifiers", ())
    engine = luxor.get_engine()
    if key == "ArrowDown":
        engine.stand_down()
    elif key == "ArrowUp":
        engine.stand_up()
    elif key == "ArrowRight":
        engine.turn_head(-5.0) if shift else engine.jump_head(backward=True)
    elif key == "ArrowLeft":
        engine.turn_head(5.0) if shift else engine.jump_head()
    elif key.lower() == "q":
        canvas.close()


def main() -> None:
    """Inicia a segunda aplicação com câmera arcball e três passadas."""
    global canvas, context, device, algorithm, camera, last_time

    canvas = RenderCanvas(
        size=(900, 700),
        title="Luxor: ↓ abaixa, ↑ levanta, ← avança, → recua, Shift+←/→ cabeça",
        update_mode="continuous", max_fps=60,
    )
    adapter = wgpu.gpu.request_adapter_sync()
    device = adapter.request_device_sync()
    context = canvas.get_context("wgpu")
    target_format = context.get_preferred_format(device.adapter)
    context.configure(device=device, format=target_format)

    algorithm = Algorithm(device)
    camera = Camera3D(95.0, 75.0, 145.0)
    camera.set_center(0.0, 22.0, 25.0)
    camera.set_angle(47.0)
    camera.set_z_planes(1.0, 500.0)
    camera.create_arcball().attach(canvas)
    create_scene(target_format)
    last_time = time.perf_counter()

    canvas.add_event_handler(on_key, "key_down")
    canvas.request_draw(draw)
    loop.run()


if __name__ == "__main__":
    main()
