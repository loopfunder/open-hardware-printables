// Shared 3D viewer adapter for Open Hardware Printables.
// Mounts https://loopfunder.com/js/hb-viewer/v1/hb-viewer.js at 1:1 real-world metres
// in workbench studio mode with labels enabled and 1-click part focus.

export const SHARED_VIEWER_URL = 'https://loopfunder.com/js/hb-viewer/v1/hb-viewer.js';
export const CATALOG_URL = './catalog.json';

// Curated 4x4 bench layout matching tools/render_studio.py (Blender Z-up metres: x, y, yawDeg)
export const BENCH_LAYOUT = Object.freeze({
  p001: [-0.28,  0.24,  14.0],
  p002: [-0.04,  0.25,  -8.0],
  p003: [ 0.15,  0.24,  18.0],
  p004: [ 0.29,  0.23, -22.0],

  p005: [-0.26,  0.07,   8.0],
  p006: [-0.09,  0.08, -10.0],
  p007: [ 0.09,  0.07,  10.0],
  p008: [ 0.27,  0.07, -14.0],

  p009: [-0.27, -0.10,  10.0],
  p010: [-0.07, -0.10,  -6.0],
  p011: [ 0.08, -0.10,  24.0],
  p012: [ 0.25, -0.10, -10.0],

  p013: [-0.22, -0.24,  16.0],
  p014: [-0.08, -0.24, -18.0],
  p015: [ 0.07, -0.24,  12.0],
  p016: [ 0.21, -0.24, -14.0],
});

export function pieceUrl(itemId) {
  const id = String(itemId || '').trim();
  return `https://loopfunder.com/help-build/open-hardware-printables/piece/${encodeURIComponent(id)}`;
}

export function placePart(piece, index = 0) {
  const id = String(piece?.item_id || piece?.id || '').trim();
  const entry = BENCH_LAYOUT[id];
  if (entry) {
    const [bx, by, yawDeg] = entry;
    return {
      position: [bx, 0, -by],
      rotationY: (yawDeg * Math.PI) / 180,
      scale: 1,
    };
  }
  const numMatch = /^p(\d{3})$/.exec(id);
  const overflowIdx = numMatch ? Math.max(0, Number(numMatch[1]) - 17) : Math.max(0, index - 16);
  const cols = 4;
  const col = overflowIdx % cols;
  const row = Math.floor(overflowIdx / cols);
  const bx = -0.27 + col * 0.18;
  const by = 0.38 + row * 0.18;
  return {
    position: [bx, 0, -by],
    rotationY: 0,
    scale: 1,
  };
}

export function fallbackCatalogFromIndex(indexData) {
  const items = Array.isArray(indexData?.items) ? indexData.items : [];
  const pieces = items
    .filter((item) => item?.built === true)
    .map((item) => {
      const mm = item.print_specs?.size_mm;
      const sizeM = Array.isArray(mm) && mm.length >= 3
        ? [mm[0] / 1000, mm[2] / 1000, mm[1] / 1000]
        : [0.08, 0.04, 0.08];
      return {
        item_id: item.id,
        id: item.id,
        title: item.part?.title ?? item.title ?? item.id,
        maker: item.builder ?? item.part?.handle ?? '~bench-fab-smith',
        piece_url: pieceUrl(item.id),
        thumbnail_url: `./thumbs/${item.id}.jpg`,
        files: {
          gltf: { url: `./parts/${item.id}/part.gltf` },
          glb: { url: `./parts/${item.id}/part.glb` },
          usdz: { url: `./parts/${item.id}/part.usdz` },
          stl: { url: `./parts/${item.id}/part.stl` },
        },
        size_m: sizeM,
      };
    });

  return {
    version: 1,
    project: {
      slug: 'open-hardware-printables',
      title: 'Open Hardware Printables',
      piece_count: pieces.length,
    },
    pieces,
  };
}

let cachedMount = null;
async function defaultMountViewer(container, options) {
  if (!cachedMount) {
    const mod = await import(SHARED_VIEWER_URL);
    cachedMount = mod.mount;
  }
  return cachedMount(container, options);
}

export function createBenchViewer({ container, onPick, mountViewer = defaultMountViewer }) {
  let handle = null;
  let builtIds = new Set();
  let pendingFocusId = null;

  return {
    async mountCatalog(indexData, liveCatalog = null) {
      const rawPieces = Array.isArray(liveCatalog?.pieces) && liveCatalog.pieces.length > 0
        ? liveCatalog.pieces.map((p) => ({
            ...p,
            item_id: p.item_id || p.id,
            piece_url: p.piece_url || pieceUrl(p.item_id || p.id),
            thumbnail_url: p.thumbnail_url || p.thumbnail?.url || `./thumbs/${p.item_id || p.id}.jpg`,
          }))
        : fallbackCatalogFromIndex(indexData).pieces;

      const resolved = {
        version: 1,
        project: {
          slug: 'open-hardware-printables',
          title: 'Open Hardware Printables',
          piece_count: rawPieces.length,
        },
        pieces: rawPieces,
      };

      builtIds = new Set(resolved.pieces.map((p) => p.item_id).filter(Boolean));
      handle = await mountViewer(container, {
        catalog: resolved,
        preset: 'studio',
        sky: 'studio',
        ground: 'grid',
        labels: true,
        animControl: false,
        place: placePart,
        onPick: (piece) => {
          const picked = typeof piece === 'string' ? piece : (piece?.item_id || piece?.id);
          if (picked && onPick) onPick(picked);
        },
      });

      if (pendingFocusId && builtIds.has(pendingFocusId) && typeof handle?.focus === 'function') {
        handle.focus(pendingFocusId);
        pendingFocusId = null;
      }
      return handle;
    },
    focus(id) {
      if (!id) return;
      if (handle && typeof handle.focus === 'function' && builtIds.has(id)) {
        handle.focus(id);
      } else {
        pendingFocusId = id;
      }
    },
    overview() {
      if (handle && typeof handle.overview === 'function') {
        handle.overview();
      } else if (handle && typeof handle.reset === 'function') {
        handle.reset();
      }
    },
  };
}
