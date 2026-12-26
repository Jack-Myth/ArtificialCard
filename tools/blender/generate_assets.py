import bpy
import bmesh
import math
import os
from mathutils import Vector

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT_DIR, "assets", "models")
TEX_DIR = os.path.join(ROOT_DIR, "assets", "textures", "texturelabs")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_gray_tex(filename, contrast=1.0, brightness=0.55):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    cache_name = f"gray_{filename}_{int(brightness*100)}"
    if cache_name in bpy.data.images:
        return bpy.data.images[cache_name]
    src = bpy.data.images.load(path, check_existing=True)
    w, h = src.size[0], src.size[1]
    img = bpy.data.images.new(cache_name, width=w, height=h, alpha=False)
    px = list(src.pixels)
    out = [0.0] * len(px)
    for i in range(0, len(px), 4):
        lum = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]
        v = (lum - 0.5) * contrast + brightness
        if v < 0.15:
            v = 0.15
        elif v > 1.0:
            v = 1.0
        out[i] = v
        out[i + 1] = v
        out[i + 2] = v
        out[i + 3] = 1.0
    img.pixels.foreach_set(out)
    img.pack()
    return img


def make_pbr_mat(
    name,
    base_color,
    metallic=0.2,
    roughness=0.4,
    emission=(0, 0, 0),
    emission_strength=0.0,
    tex_file=None,
    tex_mix=0.55,
    uv_scale=1.6,
    rough_var=0.22,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    img = load_gray_tex(tex_file, contrast=0.75, brightness=0.72) if tex_file else None
    if img is not None:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

        tex_node = nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        links.new(mapping.outputs["Vector"], tex_node.inputs["Vector"])

        # glTF 2.0 natively exports Mix(MULTIPLY, Factor=1.0) as baseColorTexture * baseColorFactor!
        mix_node = nodes.new("ShaderNodeMix")
        mix_node.data_type = 'RGBA'
        mix_node.blend_type = 'MULTIPLY'
        mix_node.inputs["Factor"].default_value = 1.0
        mix_node.inputs["A"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
        links.new(tex_node.outputs["Color"], mix_node.inputs["B"])
        links.new(mix_node.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)

    return mat


def apply_box_uv(bm, scale=0.85):
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale + 0.5, co.y * scale + 0.5
            elif ax >= ay and ax >= az:
                u, v = co.y * scale + 0.5, co.z * scale + 0.5
            else:
                u, v = co.x * scale + 0.5, co.z * scale + 0.5
            loop[uv_layer].uv = (u, v)


def add_box(name, size, location, mat, bevel_width=0.0, bevel_segments=2, rotation=(0, 0, 0), uv_scale=0.85):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel_width > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=bevel_segments,
            affect='EDGES',
            clamp_overlap=True,
        )
    apply_box_uv(bm, scale=uv_scale)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = Vector(location)
    obj.rotation_euler = rotation
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_uv_plane(name, width, height, location, mat, flip_back=False):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    hw = width * 0.5
    hh = height * 0.5
    if not flip_back:
        verts = [(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)]
        faces = [(0, 1, 2, 3)]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    else:
        verts = [(hw, -hh, 0), (-hw, -hh, 0), (-hw, hh, 0), (hw, hh, 0)]
        faces = [(0, 1, 2, 3)]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]

    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop_idx, uv in zip(poly.loop_indices, uvs):
            uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj.location = Vector(location)
    if mat:
        obj.data.materials.append(mat)
    return obj


def build_card(rarity_key, cfg):
    clear_scene()

    w = 1.0
    h = 1.45
    t = cfg["thickness"]
    bevel = cfg["bevel"]

    frame_mat = make_pbr_mat(
        "Frame",
        cfg["frame_color"],
        metallic=cfg["metallic"],
        roughness=cfg["roughness"],
        emission=cfg["frame_emission"],
        emission_strength=cfg["frame_emission_strength"],
        tex_file=cfg["frame_tex"],
        tex_mix=cfg["frame_tex_mix"],
        uv_scale=1.5,
        rough_var=0.18,
    )
    carve_mat = make_pbr_mat(
        "Carving",
        cfg["accent_color"],
        metallic=0.82,
        roughness=0.20,
        emission=cfg["accent_emission"],
        emission_strength=cfg["accent_emission_strength"],
        tex_file="metal_0.jpg",
        tex_mix=0.35,
        uv_scale=2.0,
    )
    art_mat = make_pbr_mat(
        "Art",
        cfg["art_tint"],
        metallic=0.15,
        roughness=0.40,
        tex_file=cfg["art_tex"],
        tex_mix=0.65,
        uv_scale=1.0,
    )
    back_mat = make_pbr_mat(
        "Back",
        cfg["back_color"],
        metallic=0.55,
        roughness=0.32,
        tex_file="stone_0.jpg",
        tex_mix=0.60,
        uv_scale=1.2,
    )

    # 1. Core thick slab
    add_box("CardCore", (w, h, t * 0.72), (0, 0, 0), frame_mat, bevel_width=bevel, bevel_segments=2)

    # 2. Sculpted outer raised border bars (creates recessed art well!)
    bw = cfg["border_width"]
    bh = t * 0.54
    z_top = t * 0.28
    add_box("BorderTop", (w, bw, bh), (0, h * 0.5 - bw * 0.5, z_top), frame_mat, bevel_width=bevel * 0.7)
    add_box("BorderBottom", (w, bw, bh), (0, -h * 0.5 + bw * 0.5, z_top), frame_mat, bevel_width=bevel * 0.7)
    inner_h = h - 2 * bw
    add_box("BorderLeft", (bw, inner_h, bh), (-w * 0.5 + bw * 0.5, 0, z_top), frame_mat, bevel_width=bevel * 0.7)
    add_box("BorderRight", (bw, inner_h, bh), (w * 0.5 - bw * 0.5, 0, z_top), frame_mat, bevel_width=bevel * 0.7)

    # 3. Side glowing energy groove running around the card thickness
    add_box("SideGroove", (w + 0.008, h + 0.008, t * 0.16), (0, 0, 0), carve_mat, bevel_width=0.004)

    # 4. Inner carved trim strips (front)
    trim_w = 0.022
    trim_z = z_top + bh * 0.42
    add_box("TrimTop", (w - bw * 1.4, trim_w, 0.016), (0, h * 0.5 - bw, trim_z), carve_mat)
    add_box("TrimBottom", (w - bw * 1.4, trim_w, 0.016), (0, -h * 0.5 + bw, trim_z), carve_mat)
    add_box("TrimLeft", (trim_w, h - bw * 1.4, 0.016), (-w * 0.5 + bw, 0, trim_z), carve_mat)
    add_box("TrimRight", (trim_w, h - bw * 1.4, 0.016), (w * 0.5 - bw, 0, trim_z), carve_mat)

    # 5. Recessed Front Art Plane & Back Engraved Plane
    art_w = w - 2 * bw + 0.01
    art_h = h - 2 * bw + 0.01
    add_uv_plane("CardArt", art_w, art_h, (0, 0, t * 0.37), art_mat, flip_back=False)
    add_uv_plane("CardBack", w - 0.08, h - 0.08, (0, 0, -t * 0.37), back_mat, flip_back=True)

    # 6. Back carved cross emblem
    add_box("BackEmblemV", (0.06, h * 0.55, 0.018), (0, 0, -t * 0.38), carve_mat, bevel_width=0.005)
    add_box("BackEmblemH", (w * 0.45, 0.06, 0.018), (0, 0, -t * 0.38), carve_mat, bevel_width=0.005)

    # 7. Rarity-specific 3D sculpted ornaments
    tier = cfg["tier"]
    if tier >= 1:
        for sx in (-1, 1):
            for sy in (-1, 1):
                add_box(
                    f"Corner_{sx}_{sy}",
                    (0.09, 0.09, bh * 0.72),
                    (sx * (w * 0.5 - 0.045), sy * (h * 0.5 - 0.045), z_top + 0.012),
                    carve_mat,
                    bevel_width=0.012,
                )

    if tier >= 2:
        for sx in (-1, 1):
            for fy in (-0.36, 0.0, 0.36):
                add_box(
                    f"Fin_{sx}_{fy}",
                    (0.05, 0.14, t * 0.55),
                    (sx * (w * 0.5 + 0.018), fy, 0.01),
                    carve_mat,
                    bevel_width=0.008,
                )

    if tier >= 3:
        for sy in (-1, 1):
            add_box(
                f"Gem_{sy}",
                (0.11, 0.11, 0.032),
                (0, sy * (h * 0.5 - bw * 0.5), z_top + bh * 0.46),
                carve_mat,
                bevel_width=0.01,
                rotation=(0, 0, math.radians(45)),
            )

    if tier >= 4:
        add_box("CrownCenter", (0.28, 0.08, bh * 0.9), (0, h * 0.5 + 0.03, z_top + 0.01), carve_mat, bevel_width=0.015)
        for sx in (-1, 1):
            add_box(
                f"CrownWing_{sx}",
                (0.18, 0.055, bh * 0.7),
                (sx * 0.24, h * 0.5 + 0.01, z_top + 0.008),
                frame_mat,
                bevel_width=0.01,
                rotation=(0, 0, sx * math.radians(-16)),
            )

    if tier >= 5:
        for sx in (-1, 1):
            for sy in (-1, 1):
                add_box(
                    f"Spike_{sx}_{sy}",
                    (0.12, 0.045, 0.045),
                    (sx * (w * 0.5 + 0.045), sy * (h * 0.5 + 0.025), z_top + 0.015),
                    carve_mat,
                    bevel_width=0.008,
                    rotation=(0, 0, sx * sy * math.radians(35)),
                )

    if tier >= 6:
        shard_coords = [
            (-w * 0.5 - 0.11, h * 0.35, 0.05),
            (w * 0.5 + 0.11, h * 0.35, 0.05),
            (-w * 0.5 - 0.11, -h * 0.35, 0.05),
            (w * 0.5 + 0.11, -h * 0.35, 0.05),
            (0.0, h * 0.5 + 0.13, 0.06),
        ]
        for idx, pos in enumerate(shard_coords):
            add_box(
                f"SingularityShard_{idx}",
                (0.075, 0.11, 0.045),
                pos,
                carve_mat,
                bevel_width=0.008,
                rotation=(math.radians(15), math.radians(22), math.radians(45)),
            )

    out_path = os.path.join(OUT_DIR, f"card_{rarity_key}.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB', export_materials='EXPORT')
    print(f"Exported {out_path}")


def add_slot_frame(prefix, cx, cy, w, h, z_base, pad_mat, rim_mat):
    # Dark textured metallic pad with glowing neon perimeter rim (much sleeker than flat bright slab!)
    add_box(f"{prefix}_Pad", (w, h, 0.05), (cx, cy, z_base), pad_mat, bevel_width=0.015, uv_scale=0.6)
    rim_t = 0.055
    rim_h = 0.065
    add_box(f"{prefix}_RimN", (w + rim_t, rim_t, rim_h), (cx, cy + h * 0.5, z_base + 0.012), rim_mat, bevel_width=0.008)
    add_box(f"{prefix}_RimS", (w + rim_t, rim_t, rim_h), (cx, cy - h * 0.5, z_base + 0.012), rim_mat, bevel_width=0.008)
    add_box(f"{prefix}_RimW", (rim_t, h, rim_h), (cx - w * 0.5, cy, z_base + 0.012), rim_mat, bevel_width=0.008)
    add_box(f"{prefix}_RimE", (rim_t, h, rim_h), (cx + w * 0.5, cy, z_base + 0.012), rim_mat, bevel_width=0.008)


def build_board():
    clear_scene()

    table_mat = make_pbr_mat(
        "Table", (0.09, 0.11, 0.16), metallic=0.62, roughness=0.42,
        tex_file="metal_0.jpg", tex_mix=0.72, uv_scale=0.35, rough_var=0.18
    )
    rail_mat = make_pbr_mat(
        "Rail", (0.14, 0.18, 0.25), metallic=0.82, roughness=0.28,
        tex_file="grunge_0.jpg", tex_mix=0.55, uv_scale=0.5
    )
    pad_mat = make_pbr_mat(
        "SlotPad", (0.07, 0.09, 0.14), metallic=0.75, roughness=0.30,
        tex_file="stone_0.jpg", tex_mix=0.65, uv_scale=0.9
    )
    rim_p = make_pbr_mat("RimPlayer", (0.15, 0.65, 0.95), metallic=0.7, roughness=0.2, emission=(0.12, 0.72, 1.0), emission_strength=1.5)
    rim_vg = make_pbr_mat("RimVanguard", (0.28, 0.92, 1.0), metallic=0.8, roughness=0.15, emission=(0.25, 0.95, 1.0), emission_strength=2.2)
    rim_e = make_pbr_mat("RimEnemy", (0.95, 0.22, 0.30), metallic=0.7, roughness=0.2, emission=(1.0, 0.20, 0.30), emission_strength=1.5)
    rim_evg = make_pbr_mat("RimEnemyVG", (1.0, 0.35, 0.35), metallic=0.8, roughness=0.15, emission=(1.0, 0.28, 0.32), emission_strength=2.2)
    rim_eff = make_pbr_mat("RimEffect", (0.65, 0.32, 1.0), metallic=0.7, roughness=0.2, emission=(0.68, 0.32, 1.0), emission_strength=1.5)

    # Main textured metallic tabletop (14 wide X, 10 deep Y, 0.3 thick Z)
    add_box("TableBase", (14.0, 10.0, 0.3), (0, 0, -0.15), table_mat, bevel_width=0.08, uv_scale=0.22)
    add_box("RailNorth", (14.4, 0.35, 0.42), (0, 5.1, 0.02), rail_mat, bevel_width=0.05)
    add_box("RailSouth", (14.4, 0.35, 0.42), (0, -5.1, 0.02), rail_mat, bevel_width=0.05)
    add_box("RailWest", (0.35, 10.5, 0.42), (-7.1, 0, 0.02), rail_mat, bevel_width=0.05)
    add_box("RailEast", (0.35, 10.5, 0.42), (7.1, 0, 0.02), rail_mat, bevel_width=0.05)

    # Center glowing energy line
    add_box("CenterDivider", (13.0, 0.06, 0.04), (0, 0, 0.02), rim_vg)

    # Player side (Blender -Y -> glTF +Z)
    add_slot_frame("PlayerVG", 0, -1.35, 1.45, 1.90, 0.045, pad_mat, rim_vg)
    add_slot_frame("PlayerHL", -2.1, -2.55, 1.35, 1.80, 0.025, pad_mat, rim_p)
    add_slot_frame("PlayerHR", 2.1, -2.55, 1.35, 1.80, 0.025, pad_mat, rim_p)
    add_slot_frame("PlayerEff", 4.8, -2.0, 2.4, 1.8, 0.025, pad_mat, rim_eff)

    # Enemy side (Blender +Y -> glTF -Z)
    add_slot_frame("EnemyVG", 0, 1.35, 1.45, 1.90, 0.045, pad_mat, rim_evg)
    add_slot_frame("EnemyHL", -2.1, 2.55, 1.35, 1.80, 0.025, pad_mat, rim_e)
    add_slot_frame("EnemyHR", 2.1, 2.55, 1.35, 1.80, 0.025, pad_mat, rim_e)
    add_slot_frame("EnemyEff", -4.8, 2.0, 2.4, 1.8, 0.025, pad_mat, rim_eff)

    out_path = os.path.join(OUT_DIR, "board.glb")
    bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB', export_materials='EXPORT')
    print(f"Exported {out_path}")


RARITIES = {
    "white": {
        "tier": 0, "thickness": 0.075, "bevel": 0.012, "border_width": 0.08,
        "frame_color": (0.76, 0.79, 0.84), "metallic": 0.22, "roughness": 0.50,
        "frame_emission": (0, 0, 0), "frame_emission_strength": 0.0,
        "frame_tex": "stone_0.jpg", "frame_tex_mix": 0.45,
        "accent_color": (0.90, 0.94, 0.98), "accent_emission": (0.75, 0.82, 0.95), "accent_emission_strength": 0.30,
        "art_tint": (0.58, 0.64, 0.72), "art_tex": "grunge_0.jpg", "back_color": (0.28, 0.32, 0.38),
    },
    "green": {
        "tier": 1, "thickness": 0.082, "bevel": 0.014, "border_width": 0.085,
        "frame_color": (0.16, 0.46, 0.28), "metallic": 0.52, "roughness": 0.36,
        "frame_emission": (0.04, 0.16, 0.08), "frame_emission_strength": 0.25,
        "frame_tex": "metal_0.jpg", "frame_tex_mix": 0.55,
        "accent_color": (0.28, 0.94, 0.52), "accent_emission": (0.20, 0.95, 0.48), "accent_emission_strength": 0.9,
        "art_tint": (0.36, 0.62, 0.46), "art_tex": "grunge_0.jpg", "back_color": (0.10, 0.24, 0.16),
    },
    "blue": {
        "tier": 2, "thickness": 0.090, "bevel": 0.016, "border_width": 0.09,
        "frame_color": (0.14, 0.34, 0.68), "metallic": 0.72, "roughness": 0.26,
        "frame_emission": (0.05, 0.16, 0.36), "frame_emission_strength": 0.38,
        "frame_tex": "metal_0.jpg", "frame_tex_mix": 0.58,
        "accent_color": (0.30, 0.80, 1.0), "accent_emission": (0.25, 0.82, 1.0), "accent_emission_strength": 1.2,
        "art_tint": (0.32, 0.52, 0.78), "art_tex": "grunge_0.jpg", "back_color": (0.08, 0.16, 0.34),
    },
    "purple": {
        "tier": 3, "thickness": 0.100, "bevel": 0.018, "border_width": 0.095,
        "frame_color": (0.38, 0.18, 0.64), "metallic": 0.75, "roughness": 0.24,
        "frame_emission": (0.18, 0.07, 0.34), "frame_emission_strength": 0.48,
        "frame_tex": "stone_0.jpg", "frame_tex_mix": 0.60,
        "accent_color": (0.80, 0.44, 1.0), "accent_emission": (0.78, 0.36, 1.0), "accent_emission_strength": 1.5,
        "art_tint": (0.48, 0.34, 0.68), "art_tex": "stone_0.jpg", "back_color": (0.18, 0.08, 0.30),
    },
    "gold": {
        "tier": 4, "thickness": 0.112, "bevel": 0.020, "border_width": 0.10,
        "frame_color": (0.84, 0.60, 0.18), "metallic": 0.90, "roughness": 0.20,
        "frame_emission": (0.36, 0.24, 0.04), "frame_emission_strength": 0.45,
        "frame_tex": "metal_0.jpg", "frame_tex_mix": 0.55,
        "accent_color": (1.0, 0.86, 0.30), "accent_emission": (1.0, 0.82, 0.22), "accent_emission_strength": 1.8,
        "art_tint": (0.68, 0.54, 0.28), "art_tex": "grunge_0.jpg", "back_color": (0.34, 0.24, 0.06),
    },
    "red": {
        "tier": 5, "thickness": 0.124, "bevel": 0.020, "border_width": 0.105,
        "frame_color": (0.68, 0.12, 0.16), "metallic": 0.84, "roughness": 0.22,
        "frame_emission": (0.45, 0.06, 0.08), "frame_emission_strength": 0.65,
        "frame_tex": "grunge_0.jpg", "frame_tex_mix": 0.62,
        "accent_color": (1.0, 0.28, 0.22), "accent_emission": (1.0, 0.24, 0.18), "accent_emission_strength": 2.2,
        "art_tint": (0.64, 0.26, 0.28), "art_tex": "grunge_0.jpg", "back_color": (0.30, 0.05, 0.07),
    },
    "black": {
        "tier": 6, "thickness": 0.136, "bevel": 0.022, "border_width": 0.11,
        "frame_color": (0.06, 0.05, 0.09), "metallic": 0.94, "roughness": 0.14,
        "frame_emission": (0.05, 0.02, 0.10), "frame_emission_strength": 0.45,
        "frame_tex": "stone_0.jpg", "frame_tex_mix": 0.70,
        "accent_color": (0.95, 0.78, 1.0), "accent_emission": (0.86, 0.45, 1.0), "accent_emission_strength": 2.8,
        "art_tint": (0.18, 0.14, 0.28), "art_tex": "stone_0.jpg", "back_color": (0.03, 0.03, 0.05),
    },
}

if __name__ == "__main__":
    for key, cfg in RARITIES.items():
        build_card(key, cfg)
    build_board()
    print("All TextureLabs-textured Blender assets generated successfully!")
