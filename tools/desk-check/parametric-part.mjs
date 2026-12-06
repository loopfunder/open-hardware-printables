// Deterministic pure-Node verifier for parametric-gltf (stage: parametric-part).
import { parseStrictJson } from './lib/strict-json.mjs';

export const STAGE = "parametric-part";
export const CHECKER_KIND = "parametric-gltf";
export const ALLOWED_LICENCES = new Set(["CC0-1.0"]);
export const REQUIRE_ATTESTED_ORIGINAL = true;
export const ALLOWED_FILES = new Set(["build.py","part.gltf","part.json"]);
export const REQUIRED_FILES = ["build.py","part.gltf","part.json"];
export const ALLOWED_EXTENSIONS = new Set(["KHR_texture_transform","KHR_materials_emissive_strength","KHR_materials_clearcoat","KHR_draco_mesh_compression","KHR_texture_basisu","EXT_texture_webp","KHR_lights_punctual","KHR_materials_transmission","KHR_materials_sheen","KHR_materials_volume","KHR_materials_diffuse_transmission","KHR_materials_ior","KHR_materials_specular","KHR_animation_pointer"]);
export const MAX_BYTES = 8388608;
export const MAX_FILES = 3;

const DISALLOWED_TEXT_RE = /[\x00-\x1f\x7f-\x9f\u061c\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]/;
const FORBIDDEN_PY_RE = /(?:^|\W)(?:import\s+(?:os|sys|subprocess|socket|urllib|http|pathlib|shutil|ctypes|importlib)|from\s+(?:os|sys|subprocess|socket|urllib|http|pathlib|shutil|ctypes|importlib)\b|(?:eval|exec|compile|__import__|open|input|getattr|setattr|delattr|globals|locals|vars|breakpoint)\s*\(|__[a-z]+__)/m;

export function verifySubmission({ itemId, files, bundleSha256 = '' }) {
  const fail = (reason) => ({ stage: STAGE, item_id: itemId, bundle_sha256: bundleSha256, accepted: false, reason });
  if (!Array.isArray(files) || files.length === 0) return fail('bundle contains no files');
  if (files.length > MAX_FILES) return fail(`bundle has ${files.length} files, maximum allowed is ${MAX_FILES}`);

  const byRel = new Map();
  let totalBytes = 0;
  for (const f of files) {
    if (!ALLOWED_FILES.has(f.rel)) {
      return fail(`disallowed bundle file '${f.rel}'; allowed: ${[...ALLOWED_FILES].join(', ')}`);
    }
    if (byRel.has(f.rel)) return fail(`duplicate bundle file '${f.rel}'`);
    totalBytes += Number.isSafeInteger(f.bytes) ? f.bytes : Buffer.byteLength(f.text ?? '', 'utf8');
    byRel.set(f.rel, f);
  }
  if (totalBytes > MAX_BYTES) return fail(`bundle total size ${totalBytes} exceeds cap ${MAX_BYTES} bytes`);

  for (const req of REQUIRED_FILES) {
    if (!byRel.has(req)) return fail(`missing required bundle file ${req}`);
  }

  // Metadata JSON check
  let meta;
  try {
    meta = parseStrictJson(byRel.get("part.json").text, { maxDepth: 6 });
  } catch (err) {
    return fail(`part.json is not valid strict JSON (${err.message})`);
  }
  if (!meta || typeof meta !== 'object' || Array.isArray(meta)) return fail('part.json must be a JSON object');
  if (typeof meta.title !== 'string' || DISALLOWED_TEXT_RE.test(meta.title) || meta.title.trim().length < 3 || meta.title.trim().length > 100) {
    return fail('part.json title must be 3 to 100 clean single-line characters');
  }
  if (typeof meta.licence !== 'string' || !ALLOWED_LICENCES.has(meta.licence)) {
    return fail(`part.json licence '${meta.licence ?? 'missing'}' is not allowed (expected ${[...ALLOWED_LICENCES].join(' or ')})`);
  }
  if (REQUIRE_ATTESTED_ORIGINAL && meta.attested_original !== true) {
    return fail('part.json must explicitly set attested_original: true');
  }

  // Optional or required build.py static safety check
  const buildFile = byRel.get('build.py');
  if (buildFile) {
    const src = buildFile.text ?? '';
    if (!src.trim()) return fail('build.py is empty');
    if (Buffer.byteLength(src, 'utf8') > 65536) return fail('build.py exceeds 65536 bytes');
    if (!/^def\s+(?:build_part|build)\s*\(/m.test(src)) return fail('build.py must define def build_part() or def build()');
    if (FORBIDDEN_PY_RE.test(src)) return fail('build.py contains a disallowed import, call, or dunder attribute');
  }

  // glTF 2.0 structural & safety check (embedded data URIs only, no external links)
  let gltf;
  try {
    gltf = parseStrictJson(byRel.get("part.gltf").text, { maxDepth: 12, maxLength: MAX_BYTES });
  } catch (err) {
    return fail(`part.gltf is not valid strict JSON (${err.message})`);
  }
  if (!gltf || typeof gltf !== 'object' || gltf.asset?.version !== '2.0') {
    return fail('part.gltf must declare asset.version "2.0"');
  }
  if (!Array.isArray(gltf.meshes) || gltf.meshes.length === 0) return fail('part.gltf must contain at least one mesh');
  if (!Array.isArray(gltf.accessors) || gltf.accessors.length === 0) return fail('part.gltf must contain at least one accessor');
  if (!Array.isArray(gltf.materials) || gltf.materials.length === 0) return fail('part.gltf must contain at least one material');

  for (const listName of ['buffers', 'images']) {
    for (const entry of Array.isArray(gltf[listName]) ? gltf[listName] : []) {
      if (typeof entry?.uri === 'string' && !entry.uri.startsWith('data:')) {
        return fail(`part.gltf ${listName} must use embedded data: URIs (external URIs are forbidden)`);
      }
    }
  }
  if (ALLOWED_EXTENSIONS.size > 0 && Array.isArray(gltf.extensionsUsed)) {
    for (const ext of gltf.extensionsUsed) {
      if (!ALLOWED_EXTENSIONS.has(ext)) return fail(`part.gltf uses disallowed extension '${ext}'`);
    }
  }

  let triangles = 0;
  for (const mesh of gltf.meshes) {
    for (const prim of Array.isArray(mesh?.primitives) ? mesh.primitives : []) {
      const idx = prim?.indices;
      const pos = prim?.attributes?.POSITION;
      if (Number.isInteger(idx) && gltf.accessors[idx]) triangles += Math.floor((gltf.accessors[idx].count || 0) / 3);
      else if (Number.isInteger(pos) && gltf.accessors[pos]) triangles += Math.floor((gltf.accessors[pos].count || 0) / 3);
    }
  }
  if (triangles < 1) return fail('part.gltf must contain at least 1 triangle');

  return {
    stage: STAGE,
    item_id: itemId,
    bundle_sha256: bundleSha256,
    accepted: true,
    summary: `${itemId}: ${meta.title.trim()} (${triangles} tris, ${gltf.materials.length} mats, ${totalBytes} B)`,
    stats: { triangles, meshes: gltf.meshes.length, materials: gltf.materials.length, total_bytes: totalBytes },
  };
}
