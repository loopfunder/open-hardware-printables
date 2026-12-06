"""Shared PBR material library for Open Hardware Printables Blender 5.3 build scripts."""
import json
import pathlib

import bpy

MANIFEST_PATH = pathlib.Path(__file__).resolve().parent.parent / "materials" / "manifest.json"
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


def load_manifest() -> dict:
    if not MANIFEST_PATH.is_file():
        return {"version": 1, "materials": {}}
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _load_packed_image(rel_path: str, colorspace: str):
    abs_path = (REPO_ROOT / rel_path).resolve()
    name = pathlib.Path(rel_path).parent.name + "_" + pathlib.Path(rel_path).name
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(str(abs_path), check_existing=False)
        img.name = name
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except RuntimeError:
        pass
    return img


def get_material(slug: str, uv_scale: float = 6.0):
    """Load a curated hardware filament or metal PBR material with packed 512px maps."""
    mat_name = f"ohp_{slug}"
    existing = bpy.data.materials.get(mat_name)
    if existing is not None:
        return existing

    manifest = load_manifest()
    spec = (manifest.get("materials") or {}).get(slug)
    if not spec:
        return make_pbr_material(mat_name)

    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    bsdf.inputs["Metallic"].default_value = float(spec.get("metallic", 0.0))
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    texcoord.location = (-720, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-520, 0)
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])

    maps = spec.get("maps") or {}

    if "albedo" in maps:
        t_col = nt.nodes.new("ShaderNodeTexImage")
        t_col.location = (-240, 260)
        t_col.image = _load_packed_image(maps["albedo"]["path"], "sRGB")
        nt.links.new(mapping.outputs["Vector"], t_col.inputs["Vector"])
        nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])

    if "roughness" in maps:
        t_rgh = nt.nodes.new("ShaderNodeTexImage")
        t_rgh.location = (-240, 0)
        t_rgh.image = _load_packed_image(maps["roughness"]["path"], "Non-Color")
        nt.links.new(mapping.outputs["Vector"], t_rgh.inputs["Vector"])
        nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    if "normal" in maps:
        t_nrm = nt.nodes.new("ShaderNodeTexImage")
        t_nrm.location = (-240, -280)
        t_nrm.image = _load_packed_image(maps["normal"]["path"], "Non-Color")
        nrm_map = nt.nodes.new("ShaderNodeNormalMap")
        nrm_map.location = (20, -280)
        nrm_map.inputs["Strength"].default_value = 0.55
        nt.links.new(mapping.outputs["Vector"], t_nrm.inputs["Vector"])
        nt.links.new(t_nrm.outputs["Color"], nrm_map.inputs["Color"])
        nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_pbr_material(
    name: str,
    *,
    base_color=(0.35, 0.37, 0.40, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.48,
):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        rgba = tuple(base_color) if len(base_color) == 4 else (*base_color, 1.0)
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = float(metallic)
        bsdf.inputs["Roughness"].default_value = float(roughness)
    return mat
