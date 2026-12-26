import bpy
import math
import random
from mathutils import Vector, Euler

OUT_DIR = r"C:\Users\JackMyth\Documents\Projects\ArtificialCard\assets\textures\cards_raw"


def setup_scene(bg_color=(0.015, 0.02, 0.04, 1.0)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    # Use Eevee for blazing fast high-quality glowing 3D sci-fi renders
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32

    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - High Contrast'
    except Exception:
        pass

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = bg_color
        bg.inputs[1].default_value = 0.8

    # Camera
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 42
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0, -6.2, 0.8)
    direction = Vector((0, 0, 0.2)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    # Key & Rim Lights
    for name, loc, energy, color, size in [
        ("Key", (3.5, -4.5, 4.0), 320, (0.85, 0.92, 1.0), 3.0),
        ("Rim", (-3.8, 3.0, 3.2), 260, (0.55, 0.82, 1.0), 2.5),
    ]:
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def make_mat(name, base=(0.15, 0.2, 0.3), metallic=0.85, roughness=0.22, emit=None, emit_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emit and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat


def add_prim(kind, name, loc, scale=(1, 1, 1), rot=(0, 0, 0), mat=None, **kwargs):
    if kind == 'cube':
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    elif kind == 'ico':
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kwargs.get('sub', 2), radius=0.5, location=loc, rotation=rot)
    elif kind == 'uv':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.5, location=loc, rotation=rot)
    elif kind == 'cyl':
        bpy.ops.mesh.primitive_cylinder_add(vertices=kwargs.get('verts', 24), radius=0.5, depth=1.0, location=loc, rotation=rot)
    elif kind == 'torus':
        bpy.ops.mesh.primitive_torus_add(
            major_radius=kwargs.get('maj', 1.0),
            minor_radius=kwargs.get('min', 0.05),
            major_segments=48,
            minor_segments=16,
            location=loc,
            rotation=rot,
        )
    elif kind == 'cone':
        bpy.ops.mesh.primitive_cone_add(vertices=kwargs.get('verts', 6), radius1=0.5, radius2=0.0, depth=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_beam(p1, p2, radius, mat):
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    mid = (v1 + v2) * 0.5
    length = diff.length
    if length < 1e-4:
        return
    rot = diff.to_track_quat('Z', 'Y').to_euler()
    add_prim('cyl', "Beam", mid, scale=(radius * 2, radius * 2, length), rot=rot, mat=mat, verts=12)


def render_out(card_id):
    path = f"{OUT_DIR}\\{card_id}.png"
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {path}")


def scene_weight_patch():
    setup_scene((0.02, 0.03, 0.055, 1.0))
    m_node = make_mat("Node", (0.85, 0.92, 1.0), 0.7, 0.15, (0.75, 0.90, 1.0), 4.5)
    m_gold = make_mat("Gold", (1.0, 0.85, 0.45), 0.9, 0.15, (1.0, 0.82, 0.38), 7.0)
    m_edge = make_mat("Edge", (0.5, 0.75, 1.0), 0.4, 0.2, (0.45, 0.78, 1.0), 2.8)
    m_ring = make_mat("Ring", (0.2, 0.26, 0.36), 0.9, 0.22, (0.4, 0.7, 1.0), 1.5)
    pts = []
    random.seed(11)
    for layer in range(-1, 2):
        for j in range(5):
            ang = j * (math.tau / 5.0) + layer * 0.4
            r = 1.25 if layer == 0 else 0.95
            p = (math.cos(ang) * r, math.sin(ang) * r * 0.6, layer * 1.15 + 0.25)
            pts.append(p)
            is_gold = (layer == 0 and j in (0, 2))
            add_prim('ico', f"N_{layer}_{j}", p, scale=(0.36, 0.36, 0.36) if is_gold else (0.24, 0.24, 0.24), mat=m_gold if is_gold else m_node)
    for i in range(len(pts)):
        for k in range(i + 1, len(pts)):
            if (Vector(pts[i]) - Vector(pts[k])).length < 1.85:
                add_beam(pts[i], pts[k], 0.018, m_edge)
    add_prim('torus', "Calib1", (0, 0, 0.25), rot=(1.1, 0.3, 0), mat=m_ring, maj=1.9, min=0.04)
    add_prim('torus', "Calib2", (0, 0, 0.25), rot=(0.4, 1.2, 0.3), mat=m_gold, maj=1.65, min=0.025)
    render_out("weight_patch")


def scene_backprop():
    setup_scene((0.018, 0.025, 0.05, 1.0))
    m_plane = make_mat("Plane", (0.18, 0.25, 0.38), 0.85, 0.18, (0.35, 0.65, 1.0), 1.2)
    m_bolt = make_mat("Bolt", (0.9, 0.96, 1.0), 0.4, 0.1, (0.75, 0.92, 1.0), 8.5)
    m_shield = make_mat("Shield", (0.3, 0.6, 1.0), 0.9, 0.12, (0.4, 0.8, 1.0), 4.0)
    for idx, y in enumerate([-1.4, -0.3, 0.8, 1.9]):
        add_prim('cube', f"Layer_{idx}", (0, y, 0.25), scale=(2.3 - idx * 0.22, 0.08, 2.7 - idx * 0.25), rot=(0, 0, 0.15), mat=m_plane)
    # Rebounding lightning arrows
    for z_off in [-0.65, 0.25, 1.1]:
        pts = [(0.9, 1.7, z_off), (-0.5, 0.6, z_off + 0.25), (0.45, -0.45, z_off - 0.18), (-0.75, -1.5, z_off + 0.1)]
        for a, b in zip(pts, pts[1:]):
            add_beam(a, b, 0.045, m_bolt)
        add_prim('cone', f"Tip_{z_off}", (-0.85, -1.6, z_off + 0.12), scale=(0.24, 0.24, 0.42), rot=(1.4, 0, 0.6), mat=m_bolt)
    add_prim('torus', "ReflectRing", (0, -1.4, 0.25), rot=(1.57, 0, 0.15), mat=m_shield, maj=1.35, min=0.055)
    render_out("backprop")


def scene_lora_adapter():
    setup_scene((0.01, 0.032, 0.022, 1.0))
    m_core = make_mat("Core", (0.09, 0.12, 0.15), 0.95, 0.28)
    m_chip = make_mat("Chip", (0.15, 0.95, 0.55), 0.75, 0.14, (0.2, 1.0, 0.55), 6.5)
    m_glow = make_mat("Glow", (0.4, 1.0, 0.72), 0.5, 0.1, (0.3, 1.0, 0.62), 9.0)
    # Massive dark core monolith
    add_prim('cube', "MainCore", (-0.55, 0.35, 0.25), scale=(1.9, 1.9, 2.9), rot=(0.15, 0.1, 0.45), mat=m_core)
    for k in range(-2, 3):
        add_prim('cube', f"Fin_{k}", (-0.55, 0.35, 0.25 + k * 0.52), scale=(2.02, 2.02, 0.08), rot=(0.15, 0.1, 0.45), mat=m_chip)
    # Sleek emerald LoRA cartridge plugging into right side
    add_prim('cube', "LoRA", (1.05, -0.55, 0.35), scale=(0.95, 0.42, 1.55), rot=(0.15, 0.1, 0.45), mat=m_chip)
    for i in range(3):
        add_prim('torus', f"Sync_{i}", (0.45, -0.2, 0.3), rot=(1.4, 0.2, 0.45), mat=m_glow, maj=0.85 + i * 0.38, min=0.028)
    render_out("lora_adapter")


def scene_int4_quant():
    setup_scene((0.01, 0.022, 0.048, 1.0))
    m_lens = make_mat("Lens", (0.2, 0.65, 1.0), 0.85, 0.08, (0.25, 0.75, 1.0), 4.2)
    m_beam = make_mat("Beam", (0.8, 0.95, 1.0), 0.3, 0.05, (0.45, 0.88, 1.0), 12.0)
    m_frame = make_mat("Frame", (0.12, 0.18, 0.28), 0.95, 0.22)
    # 4 compressing lenses stacked vertically
    for i in range(4):
        z = 1.65 - i * 0.95
        r = 1.35 - i * 0.24
        add_prim('torus', f"Lens_{i}", (0, 0, z), rot=(0.25, 0.15, 0), mat=m_lens, maj=r, min=0.075)
        add_prim('torus', f"Ring_{i}", (0, 0, z), rot=(0.25, 0.15, 0), mat=m_frame, maj=r + 0.14, min=0.045)
    # Thick beam compressing into razor needle
    add_prim('cyl', "TopBeam", (0, 0, 2.0), scale=(0.68, 0.68, 1.5), mat=m_beam)
    add_prim('cone', "Focus", (0, 0, 0.25), scale=(0.68, 0.68, 2.1), rot=(math.pi, 0, 0), mat=m_beam)
    add_prim('cyl', "Lance", (0, 0, -1.2), scale=(0.14, 0.14, 2.2), mat=m_beam)
    render_out("int4_quant")


def scene_flash_attn():
    setup_scene((0.008, 0.018, 0.045, 1.0))
    m_tile = make_mat("Tile", (0.12, 0.22, 0.38), 0.9, 0.2, (0.15, 0.55, 1.0), 1.4)
    m_hot = make_mat("HotTile", (0.4, 0.85, 1.0), 0.6, 0.1, (0.35, 0.85, 1.0), 8.5)
    m_sweep = make_mat("Sweep", (0.85, 0.97, 1.0), 0.2, 0.05, (0.55, 0.92, 1.0), 14.0)
    for gx in range(-3, 4):
        for gz in range(-4, 5):
            hot = abs(gx - gz * 0.5) < 1.15
            add_prim(
                'cube',
                f"T_{gx}_{gz}",
                (gx * 0.56, 0.3 + (0.25 if hot else 0.0), gz * 0.56 + 0.2),
                scale=(0.44, 0.18 if hot else 0.10, 0.44),
                rot=(0.18, -0.22, 0),
                mat=m_hot if hot else m_tile,
            )
    add_beam((-2.2, -0.35, -1.6), (2.2, -0.35, 2.2), 0.09, m_sweep)
    render_out("flash_attn")


def scene_prompt_inject():
    setup_scene((0.032, 0.01, 0.05, 1.0))
    m_wall = make_mat("Wall", (0.22, 0.12, 0.35), 0.88, 0.2, (0.65, 0.25, 1.0), 2.2)
    m_needle = make_mat("Needle", (1.0, 0.35, 0.92), 0.7, 0.1, (1.0, 0.22, 0.85), 10.5)
    m_core = make_mat("Core", (0.9, 0.5, 1.0), 0.5, 0.15, (0.85, 0.35, 1.0), 6.0)
    # Hexagonal firewall grid being shattered
    for gx in range(-2, 3):
        for gz in range(-2, 3):
            dist = math.hypot(gx, gz)
            off = 0.45 if dist < 1.3 else 0.0
            add_prim(
                'cyl',
                f"Hex_{gx}_{gz}",
                (gx * 0.72, 0.2 + off, gz * 0.72 + 0.25),
                scale=(0.56, 0.56, 0.14),
                rot=(1.57 + off * 0.6, off * 0.4, 0),
                mat=m_wall,
                verts=6,
            )
    # Glowing piercing magenta injection lance
    add_beam((1.5, -1.6, 1.85), (-0.8, 1.1, -0.7), 0.095, m_needle)
    add_prim('cone', "Tip", (-0.95, 1.25, -0.85), scale=(0.35, 0.35, 0.65), rot=(2.3, 0.2, 0.7), mat=m_needle)
    add_prim('ico', "TargetCore", (-0.3, 1.5, -0.15), scale=(0.95, 0.95, 0.95), mat=m_core)
    render_out("prompt_inject")


def scene_rlhf_align():
    setup_scene((0.01, 0.035, 0.028, 1.0))
    m_em = make_mat("Em", (0.2, 0.95, 0.6), 0.8, 0.12, (0.2, 1.0, 0.62), 6.5)
    m_gold = make_mat("Gold", (1.0, 0.88, 0.42), 0.92, 0.14, (1.0, 0.84, 0.35), 4.5)
    m_chaos = make_mat("Chaos", (1.0, 0.25, 0.35), 0.5, 0.15, (1.0, 0.2, 0.3), 7.0)
    # Harmonic gyroscope rings + serene emerald vertical beam
    add_prim('cyl', "AlignBeam", (0, 0, 0.2), scale=(0.24, 0.24, 5.2), mat=m_em)
    add_prim('ico', "Heart", (0, 0, 0.25), scale=(0.72, 0.72, 0.72), mat=m_gold)
    add_prim('torus', "G1", (0, 0, 0.25), rot=(0.9, 0.2, 0), mat=m_em, maj=1.55, min=0.055)
    add_prim('torus', "G2", (0, 0, 0.25), rot=(0.2, 1.1, 0.5), mat=m_gold, maj=1.22, min=0.045)
    add_prim('torus', "G3", (0, 0, 0.25), rot=(1.3, 0.8, 0.2), mat=m_em, maj=1.9, min=0.035)
    random.seed(42)
    for i in range(16):
        ang = i * (math.tau / 16.0)
        r = 1.9 + (i % 3) * 0.28
        add_prim('ico', f"Spark_{i}", (math.cos(ang) * r, math.sin(ang) * 0.8, -1.2 + (i % 5) * 0.6), scale=(0.14, 0.14, 0.14), mat=m_chaos if i % 3 == 0 else m_em)
    render_out("rlhf_align")


def scene_knowledge_distill():
    setup_scene((0.025, 0.01, 0.045, 1.0))
    m_teacher = make_mat("Teacher", (0.65, 0.35, 1.0), 0.75, 0.15, (0.72, 0.38, 1.0), 4.8)
    m_student = make_mat("Student", (1.0, 0.85, 0.45), 0.85, 0.1, (1.0, 0.82, 0.35), 9.5)
    m_ring = make_mat("Ring", (0.82, 0.55, 1.0), 0.8, 0.15, (0.85, 0.5, 1.0), 4.5)
    # Colossal purple celestial teacher sphere pouring golden essence into small brilliant core
    add_prim('ico', "TeacherOrb", (0, 0.2, 1.45), scale=(1.95, 1.95, 1.95), mat=m_teacher, sub=3)
    add_prim('torus', "Orbit1", (0, 0.2, 1.45), rot=(1.2, 0.35, 0), mat=m_ring, maj=1.45, min=0.04)
    add_prim('torus', "Funnel", (0, 0, 0.15), rot=(0.2, 0, 0), mat=m_ring, maj=0.78, min=0.045)
    add_beam((0, 0.1, 0.9), (0, -0.1, -0.95), 0.08, m_student)
    for k in range(5):
        add_prim('uv', f"Drop_{k}", (0, -0.05, 0.45 - k * 0.32), scale=(0.22 - k * 0.02, 0.22 - k * 0.02, 0.32), mat=m_student)
    add_prim('ico', "StudentCore", (0, -0.15, -1.05), scale=(0.75, 0.75, 0.75), mat=m_student, sub=2)
    render_out("knowledge_distill")


if __name__ == "__main__":
    scene_weight_patch()
    scene_backprop()
    scene_lora_adapter()
    scene_int4_quant()
    scene_flash_attn()
    scene_prompt_inject()
    scene_rlhf_align()
    scene_knowledge_distill()
