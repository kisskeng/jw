/* 3D plan of the unit. Units are metres; x runs west to east, z runs north to south.
   Dimensions are estimated from the photos, not taken from a survey. Needs global THREE. */
(() => {
  const CUT = 1.15, TOP = 2.5, W = 6.3, D = 4.85;
  const ROOMS = {
    all:     { at: [3.2, 0.45, 2.5], r: 13.7, az: -0.42, el: 0.95 },
    living:  { at: [1.6, 0.4, 3.45],  r: 5.4, az: -0.30, el: 0.95, label: [1.75, 0.1, 3.35], name: 'ห้องนั่งเล่น' },
    bedroom: { at: [4.8, 0.4, 3.2],   r: 5.6, az: -0.62, el: 0.85, label: [3.95, 0.1, 3.0], name: 'ห้องนอน' },
    kitchen: { at: [3.6, 0.4, 0.75],  r: 4.6, az: -0.10, el: 1.0,  label: [3.5, 0.95, 0.35], name: 'ครัวปิด' },
    bath:    { at: [1.1, 0.3, 1.05],  r: 4.3, az: 0.35,  el: 1.05, label: [1.3, 0.4, 0.75], name: 'ห้องน้ำ' },
    balcony: { at: [5.6, 0.5, 0.75],  r: 4.4, az: -0.55, el: 0.85, label: [5.6, 1.2, 0.35], name: 'ระเบียง' }
  };

  function canvasTexture(w, h, draw, rx, ry) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    return t;
  }
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const planks = (base, dark) => (g, w, h) => {
    const n = 6, ph = h / n;
    for (let i = 0; i < n; i++) {
      const off = rnd() * w;
      for (let k = -2; k < 2; k++) {
        const x = off + k * w * 0.62; g.fillStyle = base[Math.floor(rnd() * base.length)]; g.fillRect(x, i * ph, w * 0.62, ph);
        g.fillStyle = dark; g.fillRect(x, i * ph, 2, ph);
      }
      g.globalAlpha = 0.10; g.fillStyle = dark;
      for (let s = 0; s < 26; s++) g.fillRect(rnd() * w, i * ph + rnd() * ph, 60 + rnd() * 260, 1.5);
      g.globalAlpha = 1; g.fillStyle = dark; g.fillRect(0, i * ph, w, 1.5);
    }
  };
  const tiles = (base, line) => (g, w, h) => { g.fillStyle = base; g.fillRect(0, 0, w, h); g.strokeStyle = line; g.lineWidth = 4; g.strokeRect(0, 0, w, h); };

  window.Plan3D = function (host, opt = {}) {
    const still = !!opt.still, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: still });
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, still ? 3 : 2));
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.12;
    const el = renderer.domElement; el.style.cssText = 'display:block;width:100%;height:100%;touch-action:pan-y;cursor:grab';
    host.appendChild(el);

    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, 1, 0.1, 60);
    const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.8, ...o });
    const M = {
      wall: mat('#f3eff1'), cap: mat('#17141a', { roughness: 0.6 }), frame: mat('#17141a', { roughness: 0.4 }),
      oak: mat('#d3ab7d'), oakLight: mat('#dcc9b2'), white: mat('#fbfafb', { roughness: 0.35 }), taupe: mat('#a08a70', { roughness: 0.95 }), taupe2: mat('#b19b80', { roughness: 0.95 }),
      duvet: mat('#8d8a96', { roughness: 0.95 }), sheet: mat('#dedce4'), pillow: mat('#8d7463'), cushion: mat('#b95a12', { roughness: 0.95 }),
      steel: mat('#8d9096', { roughness: 0.35, metalness: 0.5 }), counter: mat('#a9a09b', { roughness: 0.4 }), cabinet: mat('#ddd7d3', { roughness: 0.5 }),
      black: mat('#0e0c10', { roughness: 0.25 }), blind: mat('#cdb48e'), porcelain: mat('#ffffff', { roughness: 0.2 }), tan: mat('#cdb9a4'),
      glass: new THREE.MeshStandardMaterial({ color: '#cfe0e6', transparent: true, opacity: 0.2, roughness: 0.05, depthWrite: false }),
      mirror: mat('#dfe8ec', { roughness: 0.08, metalness: 0.4 })
    };
    const wood = canvasTexture(1024, 768, planks(['#cdc6c0', '#c6beb8', '#d2ccc6', '#c9c2bb'], '#9d938a'), 0.55, 0.75);
    const kTile = canvasTexture(256, 256, tiles('#eeedee', '#cfcccf'), 1.7, 1.7), bTile = canvasTexture(256, 256, tiles('#c9b6a2', '#b19d88'), 1.7, 1.7), oTile = canvasTexture(256, 256, tiles('#c4c3c2', '#a5a3a2'), 2.5, 2.5);

    const box = (m, x0, y0, z0, x1, y1, z1, o = {}) => {
      const g = o.r ? rounded(x1 - x0, y1 - y0, z1 - z0, o.r) : new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0);
      const b = new THREE.Mesh(g, m); b.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
      b.castShadow = o.cast !== false; b.receiveShadow = true; (o.to || scene).add(b); return b;
    };
    function rounded(w, h, d, r) {
      const s = new THREE.Shape(), x = -w / 2 + r, y = -d / 2 + r, X = w / 2 - r, Y = d / 2 - r;
      s.moveTo(x, -d / 2); s.lineTo(X, -d / 2); s.quadraticCurveTo(w / 2, -d / 2, w / 2, y); s.lineTo(w / 2, Y); s.quadraticCurveTo(w / 2, d / 2, X, d / 2);
      s.lineTo(x, d / 2); s.quadraticCurveTo(-w / 2, d / 2, -w / 2, Y); s.lineTo(-w / 2, y); s.quadraticCurveTo(-w / 2, -d / 2, x, -d / 2);
      const b = Math.min(r, h / 3), g = new THREE.ExtrudeGeometry(s, { depth: h - 2 * b, bevelEnabled: true, bevelSize: b * 0.6, bevelThickness: b, bevelSegments: 3, curveSegments: 5 });
      g.translate(0, 0, -(h - 2 * b) / 2); g.rotateX(-Math.PI / 2); return g;
    }
    const cyl = (m, x, y, z, r1, r2, h) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(r1, r2, h, 28), m); c.position.set(x, y, z); c.castShadow = c.receiveShadow = true; scene.add(c); return c; };

    /* floors */
    const floor = (map, x0, z0, x1, z1, y = 0) => {
      const g = new THREE.BoxGeometry(x1 - x0, 0.1, z1 - z0), p = g.attributes.position, uv = g.attributes.uv;
      for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) + (x0 + x1) / 2, p.getZ(i) + (z0 + z1) / 2);
      const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map, roughness: 0.55 })); m.position.set((x0 + x1) / 2, y - 0.05, (z0 + z1) / 2); m.receiveShadow = true; scene.add(m);
    };
    floor(wood, 0, 2.1, W, D); floor(wood, 2.2, 1.45, W, 2.1); floor(bTile, 0, 0, 2.2, 2.1, -0.03); floor(kTile, 2.2, 0, 4.95, 1.45); floor(oTile, 4.95, 0, W, 1.45, -0.04);
    box(M.cap, -0.08, -0.22, -0.08, W + 0.08, -0.1, D + 0.08);

    /* walls: cut at 1.15 m, black section cap like a printed plan */
    const wall = (x0, z0, x1, z1, y0 = 0) => { box(M.wall, x0, y0, z0, x1, CUT - 0.03, z1); return box(M.cap, x0, CUT - 0.03, z0, x1, CUT, z1, { cast: false }); };
    const t = 0.1;
    /* outer walls */
    const capN = wall(-t, -t, W + t - 1.35, 0); wall(-t, D, W + t, D + t); wall(-t, 0, 0, 2.95); wall(-t, 3.85, 0, D);
    /* inner walls */
    wall(0, 2.05, 2.15, 2.15); wall(2.15, 0, 2.25, 1.42); wall(3.15, 1.4, W, 1.5); wall(3.15, 1.5, 3.25, 2.4); wall(3.15, 4.12, 3.25, D); wall(4.9, 0, 5, 0.2);
    /* front door */
    const door = box(M.oak, 0, 0, 2.97, 0.05, CUT, 3.83); door.geometry.translate(0, 0, 0.43); door.position.z = 2.97; door.rotation.y = 0.9;
    const bdoor = box(M.cabinet, 2.16, 0, 1.45, 2.2, CUT, 2.03); bdoor.geometry.translate(0, 0, -0.29); bdoor.position.set(2.18, CUT / 2, 2.03); bdoor.rotation.y = 1.0;

    /* east facade: full-height upper part appears only when seen from inside, but always shapes the sunlight */
    const upper = { e: [], n: [], w: [], s: [] }, caps = { e: [], n: [capN] };
    const hi = (key, m, ...b) => upper[key].push(box(m, ...b));
    const Z = [[1.4, 2.3], [2.9, 3.5], [4.1, D + t]];
    Z.forEach(([a, b]) => { box(M.wall, W, 0, a, W + t, CUT - 0.03, b); caps.e.push(box(M.cap, W, CUT - 0.03, a, W + t, CUT, b, { cast: false })); hi('e', M.wall, W, CUT, a, W + t, TOP, b); });
    [[2.3, 2.9], [3.5, 4.1]].forEach(([a, b]) => {
      box(M.wall, W, 0, a, W + t, 0.45, b); hi('e', M.wall, W, 2.2, a, W + t, TOP, b);
      const f = 0.045;
      [[a, a + f], [b - f, b]].forEach(([p, q]) => { box(M.frame, W - 0.02, 0.45, p, W + t + 0.02, CUT, q); hi('e', M.frame, W - 0.02, CUT, p, W + t + 0.02, 2.2, q); });
      box(M.frame, W - 0.02, 0.45, a, W + t + 0.02, 0.5, b); box(M.frame, W - 0.01, 0.82, a, W + t, 0.87, b);
      hi('e', M.frame, W - 0.02, 2.15, a, W + t + 0.02, 2.2, b);
      box(M.glass, W + 0.04, 0.5, a, W + 0.05, 2.15, b, { cast: false });
      for (let i = 0; i < 4; i++) hi('e', M.blind, W - 0.09 - (i % 2) * 0.012, 2.3 - i * 0.07, a - 0.04, W - 0.03, 2.36 - i * 0.07, b + 0.04);
    });
    hi('n', M.wall, -t, CUT, -t, W + t - 1.35, TOP, 0);

    /* the slab above: never drawn, only keeps the sun outside so light enters through the windows */
    box(Object.assign(mat('#fff'), { colorWrite: false, depthWrite: false }), -t, TOP, -t, W + t, TOP + 0.08, D + t);
    hi('w', M.wall, -t, CUT, -t, 0, TOP, D + t); hi('s', M.wall, -t, CUT, D, W + t, TOP, D + t);

    /* black-framed glass doors */
    const glazing = (axis, at, a, b, h) => {
      const f = 0.05, put = (m, p, y0, q, y1, th, o) => axis === 'x' ? box(m, at - th, y0, p, at + th, y1, q, o) : box(m, p, y0, at - th, q, y1, at + th, o);
      [a, (a + b) / 2 - f / 2, b - f].forEach(p => put(M.frame, p, 0, p + f, h, 0.035)); put(M.frame, a, h - f, b, h, 0.035); put(M.frame, a, 0, b, 0.03, 0.035); put(M.glass, a, 0.03, b, h - f, 0.006, { cast: false });
    };
    glazing('x', 3.2, 2.4, 4.12, 1.75); glazing('z', 1.45, 2.25, 3.15, 1.5); glazing('x', 4.95, 0.2, 1.4, 1.5);

    /* living */
    box(M.taupe, 1.0, 0.08, 4.0, 2.65, 0.42, 4.8, { r: 0.05 }); box(M.taupe, 1.0, 0.3, 4.56, 2.65, 0.86, 4.8, { r: 0.07 });
    [[1.0, 1.2], [2.45, 2.65]].forEach(([a, b]) => box(M.taupe, a, 0.08, 3.98, b, 0.6, 4.8, { r: 0.05 }));
    box(M.taupe2, 1.22, 0.4, 4.36, 1.8, 0.82, 4.58, { r: 0.07 }); box(M.taupe2, 1.85, 0.4, 4.36, 2.43, 0.82, 4.58, { r: 0.07 });
    box(M.oak, 2.72, 0, 4.18, 3.08, 0.74, 4.8); box(M.oakLight, 2.69, 0.74, 4.15, 3.12, 0.78, 4.82);
    box(M.oak, 0.45, 0.14, 2.17, 1.95, 0.52, 2.57); [0.95, 1.45].forEach(x => box(M.taupe, x, 0.16, 2.565, x + 0.008, 0.5, 2.575)); [[0.55, 2.24], [1.85, 2.24], [0.55, 2.5], [1.85, 2.5]].forEach(([x, z]) => cyl(M.oak, x, 0.07, z, 0.022, 0.015, 0.14));
    box(M.black, 0.55, 0.58, 2.3, 1.85, 1.32, 2.34); box(M.steel, 0.85, 0.52, 2.26, 1.55, 0.58, 2.42);

    /* bedroom */
    box(M.oakLight, 3.42, 0, 1.52, 5.36, CUT, 2.1); [3.9, 4.39, 4.87].forEach(x => box(M.taupe, x, 0.05, 2.1, x + 0.012, CUT, 2.106)); box(M.mirror, 4.42, 0.08, 2.1, 4.85, CUT - 0.05, 2.112); box(M.taupe2, 3.42, CUT, 1.52, 5.36, CUT + 0.012, 2.1, { cast: false });
    box(M.oak, 5.44, 0, 1.52, 6.22, 0.78, 1.96); for (let i = 0; i < 4; i++) box(M.white, 5.48, 0.06 + i * 0.175, 1.955, 6.18, 0.215 + i * 0.175, 1.975); box(M.oak, 5.44, 0.78, 1.52, 6.22, CUT, 1.62);
    box(M.sheet, 4.62, 0, 2.95, 6.22, 0.34, 4.8, { r: 0.05 }); box(M.duvet, 4.56, 0.2, 2.9, 6.24, 0.44, 4.18, { r: 0.06 }); box(M.pillow, 4.78, 0.36, 4.38, 5.38, 0.52, 4.74, { r: 0.07 }); box(M.duvet, 5.5, 0.36, 4.38, 6.1, 0.52, 4.74, { r: 0.07 });
    { const c = new THREE.Group(); box(M.cushion, -0.24, 0.4, -0.22, 0.24, 0.52, 0.22, { r: 0.06, to: c }); const b = box(M.cushion, -0.22, 0.5, 0.16, 0.22, 0.86, 0.26, { r: 0.05, to: c }); b.rotation.x = 0.15;
      [-0.24, 0.24].forEach(x => { const p = box(M.oak, x - 0.015, 0, -0.02, x + 0.015, 0.95, 0.02, { to: c }); p.rotation.x = 0.42; const q = box(M.oak, x - 0.015, 0, -0.02, x + 0.015, 0.56, 0.02, { to: c }); q.rotation.x = -0.6; });
      c.position.set(5.72, 0, 2.38); c.rotation.y = 0.35; scene.add(c); }

    /* kitchen */
    box(M.cabinet, 2.3, 0.08, 0.04, 4.2, 0.82, 0.6); box(M.counter, 2.28, 0.82, 0.02, 4.22, 0.87, 0.63);
    box(M.black, 2.42, 0.32, 0.55, 2.95, 0.64, 0.612); box(M.steel, 2.82, 0.36, 0.6, 2.93, 0.6, 0.618);
    [3.05, 3.45, 3.85].forEach(x => box(M.taupe, x, 0.1, 0.6, x + 0.01, 0.8, 0.604)); box(M.steel, 3.68, 0.872, 0.16, 4.1, 0.882, 0.5); box(M.counter, 3.72, 0.874, 0.2, 4.06, 0.886, 0.46); cyl(M.steel, 3.88, 1.0, 0.12, 0.012, 0.012, 0.26);
    box(M.steel, 4.27, 0.02, 0.05, 4.86, CUT, 0.68, { r: 0.03 });

    /* bathroom */
    box(M.white, 0, -0.03, 0.88, 2.15, 0.09, 0.98);
    box(M.porcelain, 0.05, 0, 1.14, 0.25, 0.78, 1.5, { r: 0.04 }); box(M.porcelain, 0.12, 0, 1.13, 0.72, 0.42, 1.51, { r: 0.12 });
    box(M.pillow, 0.03, 0.42, 1.62, 0.46, 0.68, 2.03); box(M.porcelain, 0.02, 0.68, 1.6, 0.5, 0.8, 2.04, { r: 0.03 }); box(M.steel, 0.12, 0.8, 1.7, 0.42, 0.806, 1.95); cyl(M.steel, 0.09, 0.87, 1.82, 0.014, 0.014, 0.14);
    box(M.black, 1.1, 0.75, 0.0, 1.32, 1.12, 0.1, { r: 0.02 }); box(M.tan, 0.75, 0, 0, 1.0, CUT, 0.2);

    /* balcony */
    box(M.white, 5.15, 0, 0.05, 5.95, 0.56, 0.36, { r: 0.02 }); box(M.white, 5.15, 0.6, 0.05, 5.95, 1.14, 0.36, { r: 0.02 }); [0.28, 0.87].forEach(y => { const f = cyl(M.steel, 5.42, y, 0.37, 0.2, 0.2, 0.02); f.rotation.x = Math.PI / 2; });
    for (let i = 0; i < 9; i++) { const l = box(M.frame, W - 0.02, 0.12 + i * 0.16, 0.05, W + 0.05, 0.14 + i * 0.16, 0.72); l.rotation.z = 0.5; }
    [0.05, 0.72, 1.38].forEach(z => box(M.frame, W - 0.02, -0.04, z - 0.02, W + 0.04, z > 1 ? 1.1 : 1.6, z + 0.02)); box(M.frame, W - 0.02, 1.06, 0.72, W + 0.03, 1.1, 1.38);
    for (let i = 0; i < 6; i++) box(M.frame, W, 0, 0.82 + i * 0.1, W + 0.012, 1.06, 0.832 + i * 0.1);

    /* light */
    const hemi = new THREE.HemisphereLight('#ffffff', '#d8cfc9', 2.2), sun = new THREE.DirectionalLight('#ffd9ae', 3.4);
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.02; sun.shadow.radius = 3;
    Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 30 }); sun.target.position.set(3.15, 0, 2.4); scene.add(hemi, sun, sun.target);
    const fill = new THREE.DirectionalLight('#e9e6ff', 0.55); fill.position.set(-4, 8, 9); scene.add(fill);
    const setHour = h => {
      const e = (h - 6) * 15 * Math.PI / 180, warm = Math.max(0, Math.min(1, (h - 6.5) / 4));
      sun.position.set(3.15 + 13 * Math.cos(e), 13 * Math.sin(e), 2.4 + 2.2); sun.color.set('#ffc489').lerp(new THREE.Color('#fff6ea'), warm); sun.intensity = 4.2 + 1.2 * warm; hemi.intensity = 2.1 + 0.4 * warm; draw();
    };

    /* camera */
    const s = { ...ROOMS.all, at: new THREE.Vector3(...ROOMS.all.at) }; let zoom = 1, room = 'all', tween = 0, queued = 0;
    const labels = Object.keys(ROOMS).filter(k => ROOMS[k].label).map(k => { const b = document.createElement(still ? 'span' : 'button'); b.className = 'plan-label'; b.textContent = ROOMS[k].name; if (!still) { b.type = 'button'; b.onclick = () => focus(k); } host.appendChild(b); return [k, b]; });
    const v = new THREE.Vector3();
    function render() {
      queued = 0; const w = host.clientWidth, h = host.clientHeight; if (!w || !h) return;
      if (el.dataset.s !== w + 'x' + h) { renderer.setSize(w, h, false); el.dataset.s = w + 'x' + h; cam.aspect = w / h; }
      cam.fov = 32; cam.updateProjectionMatrix();
      const fit = Math.max(1, (opt.fit || 1.18) / cam.aspect), r = s.r * zoom * fit;
      cam.position.set(s.at.x + r * Math.cos(s.el) * Math.sin(s.az), s.at.y + r * Math.sin(s.el), s.at.z + r * Math.cos(s.el) * Math.cos(s.az)); cam.lookAt(s.at); cam.updateMatrixWorld();
      const show = (list, on) => list.forEach(m => { const q = m.material; if (!m.userData.ghost) { m.userData.solid = q; m.userData.ghost = Object.assign(q.clone(), { colorWrite: false, depthWrite: false }); } m.material = on ? m.userData.solid : m.userData.ghost; });
      const E = cam.position.x < W && s.el < 1.2, N = cam.position.z > 0 && s.el < 1.2;
      show(upper.e, E); show(upper.n, N); show(upper.w, false); show(upper.s, false); caps.e.forEach(c => c.visible = !E); caps.n.forEach(c => c.visible = !N);
      renderer.render(scene, cam);
      labels.forEach(([k, b]) => { v.set(...ROOMS[k].label).project(cam); b.style.transform = `translate(-50%,-50%) translate(${(v.x + 1) / 2 * w}px,${(1 - v.y) / 2 * h}px)`; b.setAttribute('aria-pressed', k === room); });
    }
    function draw() { if (!queued) queued = requestAnimationFrame(render); }
    function go(to, ms = 700) {
      cancelAnimationFrame(tween); const a = { r: s.r * zoom, az: s.az, el: s.el, at: s.at.clone() }, z = new THREE.Vector3(...(to.at || s.at.toArray())), t0 = performance.now(); zoom = 1;
      const step = n => { const p = calm || still ? 1 : Math.min(1, (n - t0) / ms), e = p < 0.5 ? 4 * p ** 3 : 1 - (-2 * p + 2) ** 3 / 2;
        s.r = a.r + (to.r - a.r) * e; s.az = a.az + (to.az - a.az) * e; s.el = a.el + (to.el - a.el) * e; s.at.lerpVectors(a.at, z, e); render(); if (p < 1) tween = requestAnimationFrame(step); };
      tween = requestAnimationFrame(step);
    }
    function focus(k) { room = k; go(ROOMS[k]); opt.onRoom && opt.onRoom(k); }
    const top = () => { room = 'all'; go({ at: [3.15, 0, 2.43], r: 10.2, az: 0, el: 1.565 }); opt.onRoom && opt.onRoom('all'); };
    const turn = (a, e = 0) => { cancelAnimationFrame(tween); s.az += a; s.el = Math.max(0.3, Math.min(1.565, s.el + e)); draw(); };
    const scale = f => { zoom = Math.max(0.45, Math.min(1.5, zoom * f)); draw(); };

    const pts = new Map(); let gap = 0;
    el.addEventListener('pointerdown', e => { pts.set(e.pointerId, [e.clientX, e.clientY]); el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing'; });
    el.addEventListener('pointermove', e => { const p = pts.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]);
      if (pts.size === 1) turn(-dx * 0.008, dy * 0.006); else { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (gap) scale(gap / d); gap = d; } });
    ['pointerup', 'pointercancel'].forEach(n => el.addEventListener(n, e => { pts.delete(e.pointerId); gap = 0; el.style.cursor = 'grab'; }));
    el.addEventListener('wheel', e => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); scale(e.deltaY > 0 ? 1.08 : 0.93); } }, { passive: false });
    const sizeWatch = new ResizeObserver(draw); sizeWatch.observe(host);
    if (opt.view) Object.assign(s, opt.view, opt.view.at ? { at: new THREE.Vector3(...opt.view.at) } : {});
    setHour(opt.hour || 8);
    return { focus, top, turn, scale, setHour, render };
  };
})();
