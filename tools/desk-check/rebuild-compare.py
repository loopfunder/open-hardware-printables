"""Verify rebuilt parametric glTF matches submitted part.gltf within structural tolerances."""
import argparse
import json
import pathlib
import struct
import sys


def load_gltf_doc(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    if raw[:4] == b"glTF":
        if len(raw) < 20:
            raise ValueError("Truncated GLB header")
        chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
        if chunk_type != 0x4E4F534A or 20 + chunk_len > len(raw):
            raise ValueError("Invalid GLB JSON chunk")
        return json.loads(raw[20:20 + chunk_len].decode("utf-8"))
    return json.loads(raw.decode("utf-8"))


def summarize(doc: dict) -> dict:
    meshes = doc.get("meshes") or []
    accessors = doc.get("accessors") or []
    tris = 0
    verts = 0
    prims = 0
    for mesh in meshes:
        for prim in mesh.get("primitives") or []:
            prims += 1
            pos = (prim.get("attributes") or {}).get("POSITION")
            if isinstance(pos, int) and 0 <= pos < len(accessors):
                verts += int(accessors[pos].get("count") or 0)
            idx = prim.get("indices")
            if isinstance(idx, int) and 0 <= idx < len(accessors):
                tris += int(accessors[idx].get("count") or 0) // 3
            elif isinstance(pos, int) and 0 <= pos < len(accessors):
                tris += int(accessors[pos].get("count") or 0) // 3
    return {
        "meshes": len(meshes),
        "primitives": prims,
        "triangles": tris,
        "vertices": verts,
        "materials": len(doc.get("materials") or []),
    }


def compare(submitted_path: pathlib.Path, rebuilt_path: pathlib.Path) -> tuple[list[str], dict | None, dict | None]:
    if not submitted_path.is_file():
        return [f"Missing submitted glTF: {submitted_path.name}"], None, None
    if not rebuilt_path.is_file():
        return [f"Missing rebuilt glTF: {rebuilt_path.name}"], None, None
    try:
        sub = summarize(load_gltf_doc(submitted_path))
        reb = summarize(load_gltf_doc(rebuilt_path))
    except Exception as exc:
        return [f"Invalid glTF JSON: {exc}"], None, None
    errors = []
    for key in ("meshes", "primitives", "triangles", "vertices", "materials"):
        if sub[key] != reb[key]:
            errors.append(f"{key} mismatch: submitted {sub[key]} vs rebuilt {reb[key]}")
    return errors, sub, reb


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare submitted vs rebuilt parametric-kit glTF.")
    parser.add_argument("target", help="Slot directory (containing part.gltf) or submitted glTF file")
    parser.add_argument("rebuilt_pos", nargs="?", help="Optional positional rebuilt glTF path")
    parser.add_argument("--rebuilt", dest="rebuilt_flag", help="Rebuilt glTF path")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit strict JSON verdict")
    ns = parser.parse_args()

    rebuilt_arg = ns.rebuilt_flag if ns.rebuilt_flag and not ns.rebuilt_pos else (ns.rebuilt_pos if ns.rebuilt_pos and not ns.rebuilt_flag else None)
    if not rebuilt_arg:
        if ns.as_json:
            print(json.dumps({"status": "REJECTED", "errors": ["Missing --rebuilt path"]}, allow_nan=False))
            raise SystemExit(1)
        parser.error("Provide rebuilt path via --rebuilt <rebuilt.gltf> or positional <rebuilt.gltf>")

    target_path = pathlib.Path(ns.target)
    submitted_path = (target_path / "part.gltf") if target_path.is_dir() else target_path
    rebuilt_path = pathlib.Path(rebuilt_arg)
    errors, sub, reb = compare(submitted_path, rebuilt_path)

    if ns.as_json:
        verdict = {
            "status": "ACCEPTED" if not errors else "REJECTED",
            "errors": errors,
        }
        if sub is not None and reb is not None:
            verdict["metrics"] = {"submitted": sub, "rebuilt": reb}
        print(json.dumps(verdict, allow_nan=False))
        raise SystemExit(0 if not errors else 1)

    if errors:
        print(f"REBUILD_MISMATCH submitted={sub} rebuilt={reb} errors={errors}")
        raise SystemExit(1)
    print("REBUILD_MATCH", json.dumps(sub))
