"""Deterministic Blender runner for parametric-kit build.py scripts."""
import argparse
import base64
import importlib.util
import json
import mimetypes
import pathlib
import sys
import tempfile
from urllib.parse import unquote

import bpy

sys.dont_write_bytecode = True
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _export_embedded_gltf(out_gltf: pathlib.Path) -> None:
    fmt_prop = bpy.ops.export_scene.gltf.get_rna_type().properties["export_format"]
    fmt_items = {item.identifier for item in fmt_prop.enum_items}
    if out_gltf.suffix.lower() == ".glb":
        bpy.ops.export_scene.gltf(filepath=str(out_gltf), export_format="GLB", export_apply=True)
        return
    if "GLTF_EMBEDDED" in fmt_items:
        bpy.ops.export_scene.gltf(filepath=str(out_gltf), export_format="GLTF_EMBEDDED", export_apply=True)
        return
    with tempfile.TemporaryDirectory(dir=str(out_gltf.parent)) as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir)
        tmp_root = tmp_path.resolve()
        sep_gltf = tmp_path / "export.gltf"
        bpy.ops.export_scene.gltf(filepath=str(sep_gltf), export_format="GLTF_SEPARATE", export_apply=True)
        doc = json.loads(sep_gltf.read_text(encoding="utf-8"))

        def _resolve_tmp_uri(uri: str) -> pathlib.Path:
            resolved = (tmp_path / unquote(uri)).resolve()
            if not resolved.is_relative_to(tmp_root):
                raise ValueError(f"Refusing URI outside export temp dir: {uri}")
            return resolved

        for buf in doc.get("buffers") or []:
            uri = buf.get("uri")
            if isinstance(uri, str) and not uri.startswith("data:"):
                raw = _resolve_tmp_uri(uri).read_bytes()
                buf["uri"] = "data:application/octet-stream;base64," + base64.b64encode(raw).decode("ascii")
        for img in doc.get("images") or []:
            uri = img.get("uri")
            if isinstance(uri, str) and not uri.startswith("data:"):
                img_path = _resolve_tmp_uri(uri)
                mime = mimetypes.guess_type(img_path.name)[0] or "application/octet-stream"
                raw = img_path.read_bytes()
                img["uri"] = f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")
        out_gltf.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
parser = argparse.ArgumentParser(description="Build a parametric-kit slot into glTF/GLB.")
parser.add_argument("slot_dir", help="Slot directory containing build.py")
parser.add_argument("out_pos", nargs="?", help="Optional positional output glTF path")
parser.add_argument("--out", dest="out_flag", help="Output glTF path")
ns = parser.parse_args(argv)

out_arg = ns.out_flag if ns.out_flag and not ns.out_pos else (ns.out_pos if ns.out_pos and not ns.out_flag else None)
if not out_arg:
    parser.error("Provide output path via --out <out_gltf> or positional <out_gltf>")

slot_dir = pathlib.Path(ns.slot_dir).resolve()
out_gltf = pathlib.Path(out_arg).resolve()
build_py = slot_dir / "build.py"
if not build_py.is_file():
    raise SystemExit(f"Missing {build_py}")

bpy.ops.wm.read_factory_settings(use_empty=True)
spec = importlib.util.spec_from_file_location("slot_build", str(build_py))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
if hasattr(mod, "build_part"):
    mod.build_part()
out_gltf.parent.mkdir(parents=True, exist_ok=True)
_export_embedded_gltf(out_gltf)
print("BUILT_GLTF", out_gltf)
