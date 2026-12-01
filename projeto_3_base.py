"""Cena base do Projeto 3: chão, objetos simples, luz pontual e MSAA."""

from pathlib import Path
from typing import Any

import wgpu
from cena_grafos.camera3d import Camera3D
from cena_grafos.cube import Cube
from cena_grafos.node import Node
from cena_grafos.phongmaterial import PhongMaterial
from cena_grafos.pipeline import Pipeline
from cena_grafos.pointlight import PointLight
from cena_grafos.renderer import Renderer
from cena_grafos.scene import Scene
from cena_grafos.shader import Shader
from cena_grafos.sphere import Sphere
from cena_grafos.transform import Transform
from rendercanvas.glfw import RenderCanvas, loop

SHADER_PATH = Path(__file__).resolve().parent / "cena_grafos" / "lit.wgsl"

canvas: RenderCanvas
context: Any
renderer: Renderer
camera: Camera3D
scene: Scene


def make_transform(
    x: float, y: float, z: float,
    sx: float, sy: float, sz: float,
) -> Transform:
    """Escala o cubo ou esfera e depois o posiciona no mundo."""
    trf = Transform()
    trf.translate(x, y, z)
    trf.scale(sx, sy, sz)
    return trf


def create_scene(device: wgpu.GPUDevice, target_format: str) -> Scene:
    """Monta a mesa da Tarefa 2.1 sobre um chão visível."""
    light = PointLight(5.0, 9.0, 7.0, space="world")
    light.set_ambient(0.25, 0.25, 0.25)
    light.set_diffuse(0.78, 0.78, 0.78)
    light.set_specular(1.0, 1.0, 1.0)
    shader = Shader(device, str(SHADER_PATH), light=light, space="camera")
    shader.set_vertex_buffers([
        {"array_stride": 12, "step_mode": "vertex",
         "attributes": [{"format": "float32x3", "offset": 0, "var_name": "coord"}]},
        {"array_stride": 12, "step_mode": "vertex",
         "attributes": [{"format": "float32x3", "offset": 0, "var_name": "normal"}]},
    ])
    pipeline = Pipeline(
        shader, target_format, primitive={"cull_mode": "back"},
        multisample={"count": 4},
    )

    floor_material = PhongMaterial(0.35, 0.46, 0.54)
    table_material = PhongMaterial(0.70, 0.53, 0.34)
    box_material = PhongMaterial(0.95, 0.72, 0.12)
    small_material = PhongMaterial(0.12, 0.72, 0.24)
    large_material = PhongMaterial(0.85, 0.12, 0.12)
    for material in (
        floor_material, table_material, box_material, small_material, large_material,
    ):
        shader.add_material(material)

    cube = Cube(device)
    sphere = Sphere(device)
    floor = Node(
        trf=make_transform(0.0, -0.30, 0.0, 16.0, 0.30, 12.0),
        apps=[floor_material], shps=[cube],
    )
    tabletop = Node(trf=make_transform(0.0, 2.8, 0.0, 6.0, 0.35, 3.8), shps=[cube])
    legs = [
        Node(trf=make_transform(x, 0.0, z, 0.40, 2.8, 0.40), shps=[cube])
        for x in (-2.6, 2.6) for z in (-1.5, 1.5)
    ]
    table = Node(apps=[table_material], nodes=[tabletop, *legs])
    box = Node(
        trf=make_transform(-1.15, 3.15, 0.35, 1.5, 1.1, 1.2),
        apps=[box_material], shps=[cube],
    )
    small_sphere = Node(
        trf=make_transform(-1.15, 4.63, 0.35, 0.38, 0.38, 0.38),
        apps=[small_material], shps=[sphere],
    )
    large_sphere = Node(
        trf=make_transform(1.35, 3.90, -0.45, 0.75, 0.75, 0.75),
        apps=[large_material], shps=[sphere],
    )
    root = Node(
        pipeline=pipeline,
        nodes=[floor, table, box, small_sphere, large_sphere],
    )
    return Scene(root)


def draw() -> None:
    """Desenha a cena com MSAA 4×."""
    renderer.render(context.get_current_texture(), scene, camera)


def main() -> None:
    """Prepara a cena e executa o laço de desenho."""
    global canvas, context, renderer, camera, scene

    canvas = RenderCanvas(
        size=(900, 700), title="Projeto 3 - Base com MSAA 4×",
        update_mode="continuous", max_fps=60,
    )
    adapter = wgpu.gpu.request_adapter_sync()
    device = adapter.request_device_sync()
    context = canvas.get_context("wgpu")
    target_format = context.get_preferred_format(device.adapter)
    context.configure(device=device, format=target_format)

    renderer = Renderer(
        device, depth_test=True,
        clear_value=(0.16, 0.19, 0.25, 1.0),
    )
    camera = Camera3D(10.0, 8.0, 12.0)
    camera.set_center(0.0, 1.5, 0.0)
    camera.set_angle(45.0)
    camera.set_z_planes(0.1, 100.0)
    camera.create_arcball().attach(canvas)
    scene = create_scene(device, target_format)

    canvas.request_draw(draw)
    loop.run()


if __name__ == "__main__":
    main()
