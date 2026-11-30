// Inside 60 — How Your Lungs Work. Steps: 0 hook, 1 diaphragm, 2 airways, 3 air sacs (zoom), 4 gas swap (zoom), 5 breathe out, 6 recap
export async function setup({ THREE, scene, camera }) {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const lerp = (a, b, k) => a + (b - a) * k;
  const Mat = o => new THREE.MeshPhongMaterial({ shininess: 60, specular: 0x444444, ...o });
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

  scene.background = new THREE.Color(0x0d1424);
  scene.fog = new THREE.Fog(0x0d1424, 24, 48);
  scene.add(new THREE.HemisphereLight(0xf4f8ff, 0x202838, 1.5));
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(4, 8, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0x88bbff, 1.1); rim.position.set(-6, 3, -6); scene.add(rim);

  const M = new THREE.Group(); scene.add(M);

  // ---------- lungs (lathe shells) ----------
  const prof = [];
  for (let i = 0; i <= 28; i++) { const k = i / 28; const y = -1.7 + k * 3.7; const r = 1.3 * Math.pow(Math.sin(Math.PI * k), .55) * (1 - .32 * k) + .005; prof.push(new THREE.Vector2(r, y)); }
  const lungMat = Mat({ color: 0xff8fa3, emissive: 0xff3060, emissiveIntensity: .1, shininess: 30, transparent: true, opacity: .95, side: THREE.DoubleSide, depthWrite: false });
  const lungs = [];
  for (const s of [-1, 1]) {
    const g = new THREE.Group(); g.position.set(s * 1.55, .1, 0); M.add(g);
    const m = new THREE.Mesh(new THREE.LatheGeometry(prof, 48), lungMat); m.scale.set(1.0, 1, .85); m.rotation.z = -s * .08; g.add(m);
    lungs.push(g);
  }

  // ---------- airway tree ----------
  const airMat = Mat({ color: 0xf2f6ff, emissive: 0x6aa8ff, emissiveIntensity: .15, shininess: 80 });
  const tree = new THREE.Group(); M.add(tree);
  const trachea = [V(0, 4.3, .1), V(0, 3.0, .1), V(0, 1.9, .1)];
  tree.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(trachea), 30, .2, 14), airMat));
  for (let i = 0; i < 10; i++) { const r = new THREE.Mesh(new THREE.TorusGeometry(.215, .03, 6, 20), airMat); r.rotation.x = Math.PI / 2; r.position.set(0, 4.1 - i * .22, .1); tree.add(r); }
  const leaves = []; // chains of points from the top of the windpipe to each tip
  const branch = (chain, dir, len, r, depth) => {
    const a = chain[chain.length - 1];
    const b = a.clone().add(dir.clone().multiplyScalar(len));
    tree.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([a, a.clone().lerp(b, .5).add(V(0, 0, (rnd() - .5) * .1)), b]), 8, r, 8), airMat));
    const j = new THREE.Mesh(new THREE.SphereGeometry(r * 1.05, 8, 6), airMat); j.position.copy(b); tree.add(j);
    const nc = [...chain, b];
    if (depth === 0) { leaves.push(nc); const tip = new THREE.Mesh(new THREE.SphereGeometry(.07, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffb0c0 })); tip.position.copy(b); tree.add(tip); return; }
    for (const s of [-1, 1]) {
      const d = dir.clone().applyAxisAngle(V(0, 0, 1), s * (.42 + rnd() * .2)).applyAxisAngle(V(0, 1, 0), (rnd() - .5) * 1.2).normalize();
      branch(nc, d, len * .72, r * .72, depth - 1);
    }
  };
  for (const s of [-1, 1]) branch([V(0, 4.3, .1), V(0, 1.9, .1)], V(s * .8, -.6, 0).normalize(), .95, .14, 4);

  // ---------- diaphragm ----------
  const diaMat = Mat({ color: 0xd04a5a, emissive: 0xff3040, emissiveIntensity: .1, shininess: 40, side: THREE.DoubleSide });
  const dia = new THREE.Mesh(new THREE.SphereGeometry(3.2, 48, 16, 0, Math.PI * 2, 0, Math.PI * .38), diaMat);
  dia.scale.set(1.05, .5, .75); M.add(dia);
  // ---------- air particles ----------
  const paths = leaves.map(c => new THREE.CatmullRomCurve3(c, false, 'catmullrom', .2));
  const air = [];
  const airPMat = () => new THREE.MeshBasicMaterial({ color: 0xbfe8ff, transparent: true, opacity: 0, depthWrite: false });
  for (let i = 0; i < 90; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.07, 8, 6), airPMat()); M.add(m); air.push({ m, p: paths[i % paths.length], o: rnd() }); }

  // ---------- zoom: alveoli cluster (far to the side) ----------
  const Z = new THREE.Group(); Z.position.set(40, 0, 0); scene.add(Z);
  const sacMat = Mat({ color: 0xffb3c2, emissive: 0xff5070, emissiveIntensity: .12, shininess: 50, transparent: true, opacity: .5, side: THREE.DoubleSide, depthWrite: false });
  Z.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(0, 4.5, 0), V(0, 2.6, 0), V(0, 1.5, 0)]), 20, .35, 12), airMat));
  const sacs = [];
  for (let i = 0; i < 13; i++) {
    const a = i * 2.399, h = i / 13; const p = V(Math.cos(a) * (.6 + 1.0 * Math.sin(h * Math.PI)), 1.2 - h * 2.6, Math.sin(a) * (.6 + 1.0 * Math.sin(h * Math.PI)) * .8);
    const m = new THREE.Mesh(new THREE.SphereGeometry(.62, 24, 16), sacMat); m.position.copy(p); Z.add(m); sacs.push(m);
  }
  // capillary net around the sacs
  const capPts = [];
  for (let i = 0; i <= 80; i++) { const k = i / 80; const a = k * Math.PI * 7 + Math.sin(k * 40) * .6; const y = 2.0 - k * 4.2; const rr = 1.2 + .3 * Math.sin(k * 23); capPts.push(V(Math.cos(a) * rr, y, Math.sin(a) * rr * .85)); }
  const capCurve = new THREE.CatmullRomCurve3(capPts);
  const capGeo = new THREE.TubeGeometry(capCurve, 400, .075, 8);
  const cols = []; const pos = capGeo.attributes.position; const cB = new THREE.Color(0x3a6bff), cR = new THREE.Color(0xff2a3a), tc = new THREE.Color();
  for (let i = 0; i < pos.count; i++) { const k = Math.min(1, Math.max(0, (2.0 - pos.getY(i)) / 4.2)); tc.copy(cB).lerp(cR, ease(k)); cols.push(tc.r, tc.g, tc.b); }
  capGeo.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  const capMat = Mat({ vertexColors: true, emissive: 0x200008, shininess: 70 });
  Z.add(new THREE.Mesh(capGeo, capMat));
  const rbc = [];
  for (let i = 0; i < 40; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.09, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffffff })); Z.add(m); rbc.push({ m, o: i / 40 }); }
  // gas dots: O2 (cyan) from a sac center to the nearest capillary point, CO2 (orange) the other way
  const gas = [];
  for (let i = 0; i < 46; i++) {
    const sac = sacs[i % sacs.length].position; const cp = capCurve.getPoint(rnd());
    const near = capPts.reduce((b, p) => p.distanceTo(sac) < b.distanceTo(sac) ? p : b, capPts[0]);
    const o2 = i % 2 === 0;
    const m = new THREE.Mesh(new THREE.SphereGeometry(o2 ? .08 : .1, 8, 6), new THREE.MeshBasicMaterial({ color: o2 ? 0x6ff2ff : 0xffa040, transparent: true, opacity: 0, depthWrite: false }));
    Z.add(m); gas.push({ m, a: sac.clone(), b: near.clone().lerp(cp, .1), o2, o: rnd() });
  }

  const shots = [
    [[0, .6, 16.5], [0, .2, 0]],          // hook
    [[3.2, -1.2, 13.5], [0, -.9, 0]],     // diaphragm
    [[0, 3.0, 11.5], [0, 1.3, 0]],        // airways
    [[40, .8, 11.0], [40, .3, 0]],        // air sacs
    [[42.2, .4, 7.5], [40.3, .2, 0]],     // swap
    [[0, .6, 16.0], [0, .2, 0]],          // breathe out
    [[0, .8, 17.5], [0, .3, 0]],          // recap
  ];
  const cur = { p: V(), q: V() };
  let lastT = 0, flow = 0;

  function update(t, si, lt, sd) {
    const prev = shots[Math.max(0, si - 1)], now = shots[si];
    const k = si === 0 ? 1 : ease(lt / 1.3);
    cur.p.set(...prev[0].map((v, i) => lerp(v, now[0][i], k)));
    cur.q.set(...prev[1].map((v, i) => lerp(v, now[1][i], k)));
    const o = Math.sin(t * .2) * .12;
    const cx = cur.q.x;
    camera.position.set(cx + (cur.p.x - cx) * Math.cos(o) - cur.p.z * Math.sin(o), cur.p.y, cur.p.z * Math.cos(o) + (cur.p.x - cx) * Math.sin(o));
    camera.lookAt(cur.q);
    const dt = Math.max(0, Math.min(.1, t - lastT)); lastT = t;

    // breathing: 0 = empty, 1 = full
    const cyc = .5 - .5 * Math.cos(t * Math.PI * 2 / 4.6);
    const b = si === 1 ? ease((lt - .3) / 2.6) : si === 5 ? 1 - ease((lt - .3) / 2.6) : cyc;
    lungs.forEach(g => g.scale.set(1 + .09 * b, 1 + .06 * b, 1 + .09 * b));
    dia.scale.y = .42 - .2 * b; dia.position.set(0, -1.4 - .35 * b - 3.2 * dia.scale.y, 0);
    diaMat.emissiveIntensity = .1 + (si === 1 || si === 5 ? .4 + .2 * Math.sin(t * 5) : 0);

    // cutaway after the hook
    const xr = si === 0 ? ease((lt - 2.6) / 1.2) : 1;
    lungMat.opacity = .95 - .6 * xr; lungMat.depthWrite = lungMat.opacity > .9;
    airMat.emissiveIntensity = .15 + (si === 2 ? .5 + .2 * Math.sin(t * 4) : 0);

    // air particles: travel down while filling, back up while emptying
    flow += dt;
    const show = xr * (si === 3 || si === 4 ? 0 : 1);
    air.forEach(({ m, p, o: oo }) => {
      const u = Math.min(.999, Math.max(0, oo * .3 + b * .72));
      m.position.copy(p.getPoint(u));
      m.material.opacity = show * (.35 + .65 * Math.min(1, u * 4));
      m.material.color.setHex(b > .5 && si === 5 ? 0xd8c8b0 : 0xbfe8ff);
    });

    // zoom cluster
    const zb = .5 - .5 * Math.cos(t * Math.PI * 2 / 3.2);
    sacs.forEach((m, i) => m.scale.setScalar(1 + .08 * Math.sin(t * 1.9 + i * .1) + .05 * zb));
    sacMat.emissiveIntensity = .12 + (si === 3 ? .35 + .15 * Math.sin(t * 3) : 0);
    rbc.forEach(({ m, o: oo }) => { const u = (flow * .05 + oo) % 1; m.position.copy(capCurve.getPoint(u)); tc.copy(cB).lerp(cR, ease(u)); m.material.color.copy(tc).offsetHSL(0, 0, .15); });
    gas.forEach(({ m, a, b: bb, o2, o: oo }) => {
      const u = (flow * .35 + oo) % 1;
      if (o2) m.position.copy(a).lerp(bb, u); else m.position.copy(bb).lerp(a, u);
      m.material.opacity = (si === 4 ? 1 : si === 3 ? .25 : 0) * Math.min(1, u * 6, (1 - u) * 6);
    });
  }
  return { update };
}
