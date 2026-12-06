"""Generate deterministic 512x512 seamless PBR textures for Open Hardware Printables."""
import hashlib
import json
import math
import pathlib
import struct
import zlib

from PIL import Image

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MATS_DIR = REPO_ROOT / "kit" / "materials"

MATERIALS = {
    "matte_carbon_pla": {
        "label": "Matte Carbon-Fiber PLA",
        "base_rgb": (42, 46, 52),
        "metallic": 0.05,
        "roughness_base": 0.56,
        "roughness_var": 0.08,
        "layer_freq": 48,
        "layer_amp": 0.35,
        "grain_amp": 0.45,
        "normal_strength": 0.38,
        "density_g_cm3": 1.28,
        "seed": 101,
    },
    "signal_orange_petg": {
        "label": "Signal Orange PETG",
        "base_rgb": (212, 86, 34),
        "metallic": 0.02,
        "roughness_base": 0.38,
        "roughness_var": 0.07,
        "layer_freq": 56,
        "layer_amp": 0.42,
        "grain_amp": 0.20,
        "normal_strength": 0.30,
        "density_g_cm3": 1.27,
        "seed": 202,
    },
    "slate_blue_pla": {
        "label": "Industrial Slate PLA",
        "base_rgb": (64, 92, 118),
        "metallic": 0.03,
        "roughness_base": 0.48,
        "roughness_var": 0.07,
        "layer_freq": 52,
        "layer_amp": 0.36,
        "grain_amp": 0.28,
        "normal_strength": 0.28,
        "density_g_cm3": 1.24,
        "seed": 303,
    },
    "warm_sand_pla": {
        "label": "Warm Stone Matte PLA",
        "base_rgb": (176, 166, 148),
        "metallic": 0.0,
        "roughness_base": 0.58,
        "roughness_var": 0.08,
        "layer_freq": 44,
        "layer_amp": 0.28,
        "grain_amp": 0.42,
        "normal_strength": 0.32,
        "density_g_cm3": 1.24,
        "seed": 404,
    },
    "anodized_gunmetal": {
        "label": "Bead-Blasted Anodized Gunmetal",
        "base_rgb": (62, 68, 78),
        "metallic": 0.72,
        "roughness_base": 0.34,
        "roughness_var": 0.08,
        "layer_freq": 12,
        "layer_amp": 0.14,
        "grain_amp": 0.55,
        "normal_strength": 0.25,
        "density_g_cm3": 1.27,
        "seed": 505,
    },
    "satin_brass": {
        "label": "Machined Satin Brass",
        "base_rgb": (184, 148, 76),
        "metallic": 0.85,
        "roughness_base": 0.28,
        "roughness_var": 0.06,
        "layer_freq": 64,
        "layer_amp": 0.22,
        "grain_amp": 0.30,
        "normal_strength": 0.22,
        "density_g_cm3": 8.50,
        "seed": 606,
    },
}


def _hash2d(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return (n & 0xFFFF) / 65535.0


def _tile_noise(u: float, v: float, period: int, seed: int) -> float:
    x = u * period
    y = v * period
    ix = int(math.floor(x))
    iy = int(math.floor(y))
    fx = x - ix
    fy = y - iy
    sx = fx * fx * (3.0 - 2.0 * fx)
    sy = fy * fy * (3.0 - 2.0 * fy)
    x0 = ix % period
    y0 = iy % period
    x1 = (ix + 1) % period
    y1 = (iy + 1) % period
    n00 = _hash2d(x0, y0, seed)
    n10 = _hash2d(x1, y0, seed)
    n01 = _hash2d(x0, y1, seed)
    n11 = _hash2d(x1, y1, seed)
    nx0 = n00 + (n10 - n00) * sx
    nx1 = n01 + (n11 - n01) * sx
    return nx0 + (nx1 - nx0) * sy


def generate_material(slug: str, spec: dict, size: int = 512) -> dict:
    out_dir = MATS_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    seed = spec["seed"]
    br, bg, bb = spec["base_rgb"]
    rbase = spec["roughness_base"]
    rvar = spec["roughness_var"]
    lfreq = spec["layer_freq"]
    lamp = spec["layer_amp"]
    gamp = spec["grain_amp"]
    nstr = spec["normal_strength"]

    heights = [0.0] * (size * size)
    albedo_px = bytearray(size * size * 3)
    rough_px = bytearray(size * size)

    for y in range(size):
        v = y / size
        # Horizontal FDM extrusion micro-layer lines + slight weave
        layer_wave = 0.5 + 0.5 * math.sin(2.0 * math.pi * v * lfreq)
        for x in range(size):
            u = x / size
            n_coarse = _tile_noise(u, v, 8, seed)
            n_med = _tile_noise(u, v, 24, seed + 17)
            n_fine = _tile_noise(u, v, 64, seed + 53)
            grain = 0.25 * n_coarse + 0.35 * n_med + 0.40 * n_fine
            h = lamp * layer_wave + gamp * grain
            idx = y * size + x
            heights[idx] = h

            # Subtle value variation on albedo (never flat plastic, never noisy)
            shade = 0.90 + 0.16 * (0.4 * n_coarse + 0.35 * n_med + 0.25 * layer_wave)
            albedo_px[idx * 3] = max(0, min(255, int(br * shade)))
            albedo_px[idx * 3 + 1] = max(0, min(255, int(bg * shade)))
            albedo_px[idx * 3 + 2] = max(0, min(255, int(bb * shade)))

            rval = rbase + rvar * (grain - 0.5) * 2.0 + 0.03 * (0.5 - layer_wave)
            rough_px[idx] = max(20, min(245, int(rval * 255)))

    normal_px = bytearray(size * size * 3)
    for y in range(size):
        ym = (y - 1) % size
        yp = (y + 1) % size
        for x in range(size):
            xm = (x - 1) % size
            xp = (x + 1) % size
            dx = (heights[y * size + xp] - heights[y * size + xm]) * nstr * 2.2
            dy = (heights[yp * size + x] - heights[ym * size + x]) * nstr * 2.2
            nx = -dx
            ny = -dy
            nz = 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            idx = (y * size + x) * 3
            normal_px[idx] = max(0, min(255, int((nx * inv * 0.5 + 0.5) * 255)))
            normal_px[idx + 1] = max(0, min(255, int((ny * inv * 0.5 + 0.5) * 255)))
            normal_px[idx + 2] = max(0, min(255, int((nz * inv * 0.5 + 0.5) * 255)))

    files = {}
    for kind, mode, raw in (
        ("albedo", "RGB", bytes(albedo_px)),
        ("roughness", "L", bytes(rough_px)),
        ("normal", "RGB", bytes(normal_px)),
    ):
        img = Image.frombytes(mode, (size, size), raw)
        out_path = out_dir / f"{kind}.jpg"
        img.save(out_path, format="JPEG", quality=88, optimize=True)
        digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
        files[kind] = {
            "path": f"kit/materials/{slug}/{kind}.jpg",
            "sha256": digest,
            "bytes": out_path.stat().st_size,
        }

    return {
        "label": spec["label"],
        "metallic": spec["metallic"],
        "roughness": spec["roughness_base"],
        "density_g_cm3": spec["density_g_cm3"],
        "base_rgb": list(spec["base_rgb"]),
        "maps": files,
    }


def main():
    MATS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {"version": 1, "resolution": 512, "materials": {}}
    for slug, spec in MATERIALS.items():
        manifest["materials"][slug] = generate_material(slug, spec)
        print(f"MATERIAL_OK {slug}")
    (MATS_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"MANIFEST_OK {len(manifest['materials'])} materials")


if __name__ == "__main__":
    main()
