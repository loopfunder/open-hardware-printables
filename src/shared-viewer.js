// Shared 3D viewer adapter for Open Hardware Printables.
// Mounts https://loopfunder.com/js/hb-viewer/v1/hb-viewer.js at 1:1 real-world metres
// in workbench studio mode with labels enabled and 1-click part focus.

export const SHARED_VIEWER_URL = 'https://loopfunder.com/js/hb-viewer/v1/hb-viewer.js';
export const CATALOG_URL = './catalog.json';

// Four original rows and a compact fifth row (Blender Z-up metres: x, y, yawDeg).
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

  p017: [-0.30,  0.43,   9.0],
  p021: [-0.18,  0.43,  -8.0],
  p025: [-0.07,  0.43,  15.0],
  p026: [ 0.07,  0.43,  -7.0],
  p028: [ 0.27,  0.43,   6.0],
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
  const by = 0.62 + row * 0.18;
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

async function defaultMountViewer(container, options) {
  const { mount } = await import(SHARED_VIEWER_URL);
  // Keep the viewer's credit link, close button and event handlers intact.
  // Dock it below the image so narrow screens show the maker and the whole model.
  const dockCredit = () => {
    const credit = container.querySelector('.hbv-credit-chip');
    if (credit) container.after(credit);
  };
  const viewer = await mount(container, {
    ...options,
    onPick(piece) {
      dockCredit();
      options.onPick(piece);
    },
  });
  if (!viewer.scene) return viewer;

  // Use V1's own fit calculation at the current canvas aspect ratio.
  const { computeCameraPose, computePlacementBounds, resolvePlacements } =
    await import(new URL('./core.js', SHARED_VIEWER_URL).href);
  const layout = resolvePlacements(options.catalog.pieces, { place: options.place });
  const fit = (items) => {
    const aspect = container.clientWidth / container.clientHeight;
    const { target, distance } = computeCameraPose(computePlacementBounds(items), aspect, options.camera);
    viewer.setCamera({ ...options.camera, target, distance });
  };
  return {
    ...viewer,
    focus(id, { initial = false } = {}) {
      viewer.focus(id);
      dockCredit();
      // On a direct link, the GLB has not yet loaded. Fit the rotated footprint
      // until the viewer can use the actual model bounds for later selections.
      if (initial) {
        const item = layout.find(p => p.itemId === id);
        if (!item) return;
        const [w, h, d] = item.footprint;
        const c = Math.abs(Math.cos(item.rotationY));
        const s = Math.abs(Math.sin(item.rotationY));
        fit([{ ...item, footprint: [w * c + d * s, h, w * s + d * c] }]);
      }
    },
    overview() {
      container.parentElement?.querySelector('.hbv-credit-close')?.click();
      viewer.frame();
      // V1 frame() alone returns to a generic 15° scene angle.
      fit(layout);
    },
  };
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
        // The shared bench defaults to 18 resident pieces. Keep all built parts
        // visible in the overview without changing the loader's concurrency.
        maxLoaded: rawPieces.length,
        look: 'studio',
        camera: { elevation: 42, azimuth: -14 },
        sky: 'studio',
        ground: 'grid',
        labels: true,
        // Invisible footprint lines still participate in Three.js raycasts.
        placeholder: 'none',
        animControl: false,
        place: placePart,
        onPick: (piece) => {
          const picked = typeof piece === 'string' ? piece : (piece?.item_id || piece?.id);
          if (picked && onPick) onPick(picked);
        },
      });

      // V1's picture gallery has no camera. Its visibility API selects images
      // without rebuilding the original cards or their maker links.
      if (handle?.scene === null && typeof handle.setVisible === 'function') {
        const gallery = handle;
        handle = {
          ...gallery,
          focus: id => gallery.setVisible([id]),
          overview: () => gallery.setVisible(null),
        };
      }

      if (pendingFocusId && builtIds.has(pendingFocusId) && typeof handle?.focus === 'function') {
        handle.focus(pendingFocusId, { initial: true });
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
      pendingFocusId = null;
      if (typeof handle?.overview === 'function') {
        handle.overview();
      } else if (typeof handle?.frame === 'function') {
        handle.frame();
      } else if (handle && typeof handle.reset === 'function') {
        handle.reset();
      }
    },
  };
}
