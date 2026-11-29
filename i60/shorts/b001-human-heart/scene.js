// Inside 60 — How Your Heart Works. Steps: 0 hook beat, 1 two pumps, 2 fill (right side), 3 lungs, 4 body (left side), 5 valves, 6 recap
// Viewer's left = the heart's RIGHT side (blue), viewer's right = the heart's LEFT side (red), like a textbook diagram.
export async function setup({ THREE, scene, camera }) {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const lerp = (a, b, k) => a + (b - a) * k;
  const Mat = o => new THREE.MeshPhongMaterial({ shininess: 60, specular: 0x444444, ...o });
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  const BLUE = 0x2f6bff, RED = 0xff2a3a;

  scene.background = new THREE.Color(0x120d1c);
  scene.fog = new THREE.Fog(0x120d1c, 26, 52);
  scene.add(new THREE.HemisphereLight(0xfff0f4, 0x301828, 1.5));
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(4, 8, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0xff8899, 1.2); rim.position.set(-6, 3, -6); scene.add(rim);

  const M = new THREE.Group(); scene.add(M);

  // ---------- heart shell (opaque in the hook, then cut away) ----------
  const shellMat = Mat({ color: 0xc8283a, emissive: 0x400010, shininess: 90, specular: 0x886666, transparent: true, opacity: 1 });
  const shell = new THREE.Group(); M.add(shell);
  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), shellMat); body.scale.set(1.75, 2.05, 1.45); body.rotation.z = .38; body.position.set(0, -.15, 0); shell.add(body);
  const raB = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), shellMat); raB.scale.set(.85, .8, .8); raB.position.set(-1.05, .75, .1); shell.add(raB);
  const auB = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), shellMat); auB.scale.set(.5, .32, .35); auB.position.set(1.05, .95, .55); auB.rotation.z = -.4; shell.add(auB);
  const apexBall = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), shellMat); apexBall.scale.set(.9, 1.0, .8); apexBall.position.set(.55, -1.65, .05); shell.add(apexBall);
  // coronary vessels on the surface
  const corMat = Mat({ color: 0xffd0a0, emissive: 0x402000, shininess: 30, transparent: true, opacity: 1 });
  const cor1 = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-.2, 1.3, 1.25), V(.1, .4, 1.5), V(.35, -.6, 1.45), V(.6, -1.9, .95)]), 40, .06, 8), corMat); shell.add(cor1);
  const cor2 = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(.1, .4, 1.5), V(.9, .2, 1.25), V(1.5, -.4, .7)]), 30, .045, 8), corMat); shell.add(cor2);
  [[V(-.1, .8, 1.45), V(-.7, .2, 1.3), V(-1.0, -.6, .9)], [V(.3, -.3, 1.45), V(.8, -.9, 1.1), V(1.0, -1.5, .6)], [V(-.9, 1.0, 1.0), V(-1.5, .3, .6), V(-1.4, -.6, .3)]].forEach(pts => shell.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, .035, 6), corMat)));

  // ---------- chambers ----------
  const cham = (c, sx, sy, sz, x, y, z) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 28), Mat({ color: c, emissive: c, emissiveIntensity: .15, transparent: true, opacity: 0, shininess: 100, depthWrite: false }));
    m.scale.set(sx, sy, sz); m.position.set(x, y, z); M.add(m); m.userData.s = V(sx, sy, sz); return m;
  };
  const RA = cham(BLUE, .62, .55, .55, -.85, .85, .15);
  const RV = cham(BLUE, .72, .95, .6, -.45, -.65, .3);
  const LA = cham(RED, .58, .52, .52, .8, .95, -.15);
  const LV = cham(RED, .78, 1.1, .66, .5, -.75, 0);
  const septum = new THREE.Mesh(new THREE.BoxGeometry(.12, 2.6, 1.0), Mat({ color: 0xffb0b8, transparent: true, opacity: 0, depthWrite: false }));
  septum.position.set(.05, -.1, .1); septum.rotation.z = .25; M.add(septum);

  // ---------- valves (two flaps each) ----------
  const valveMat = Mat({ color: 0xfff2d0, emissive: 0xffc040, emissiveIntensity: 0, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false });
  const valves = [];
  const mkValve = (x, y, z, r) => {
    const g = new THREE.Group(); g.position.set(x, y, z); M.add(g);
    const flaps = [];
    for (const s of [-1, 1]) { const p = new THREE.Group(); p.position.x = s * r; const f = new THREE.Mesh(new THREE.CircleGeometry(r, 20, 0, Math.PI), valveMat); f.rotation.x = -Math.PI / 2; f.rotation.z = s > 0 ? Math.PI / 2 : -Math.PI / 2; p.add(f); g.add(p); flaps.push({ p, s }); }
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r * 1.05, .035, 8, 28).rotateX(Math.PI / 2), valveMat); g.add(ring);
    valves.push({ g, flaps }); return g;
  };
  mkValve(-.62, .25, .25, .26); // tricuspid
  mkValve(.66, .3, -.05, .26); // mitral
  mkValve(-.15, 1.15, .45, .2); // pulmonary
  mkValve(.25, 1.25, .05, .2); // aortic

  // ---------- great vessels ----------
  const vessel = (pts, r, c) => { const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 60, r, 14), Mat({ color: c, emissive: c, emissiveIntensity: .12, transparent: true, opacity: .9 })); M.add(m); return m; };
  const vcPts = [V(-1.05, 4.2, .1), V(-1.0, 2.6, .15), V(-.9, 1.3, .15)];
  const ivcPts = [V(-.9, -4.6, -.6), V(-1.15, -2.0, -.3), V(-1.0, .3, .05)];
  const aoPts = [V(.45, .5, 0), V(.3, 1.6, .05), V(.1, 2.75, 0), V(-.55, 2.95, -.25), V(-.75, 2.3, -.6), V(-.5, .5, -1.1), V(-.2, -4.6, -1.3)];
  const paPts = [V(-.2, .2, .45), V(-.15, 1.6, .45), V(0, 2.2, .2)];
  const pvL = [V(-3.0, 1.9, -.6), V(-1.4, 1.5, -.7), V(.2, 1.15, -.6), V(.7, 1.0, -.25)];
  const pvR = [V(3.0, 1.9, -.6), V(1.8, 1.5, -.5), V(.95, 1.1, -.25)];
  const paL = [V(0, 2.2, .2), V(-1.4, 2.3, 0), V(-3.0, 2.0, -.3)];
  const paR = [V(0, 2.2, .2), V(1.4, 2.4, .1), V(3.0, 2.0, -.3)];
  const vMats = [vessel(vcPts, .26, BLUE), vessel(ivcPts, .28, BLUE), vessel(aoPts, .3, RED), vessel(paPts, .27, BLUE), vessel(paL, .2, BLUE), vessel(paR, .2, BLUE), vessel(pvL, .17, RED), vessel(pvR, .17, RED)];
  vMats.forEach(v => v.material.opacity = 0);

  // ---------- lungs ----------
  const lungs = [];
  const lungMat = Mat({ color: 0xff9aa8, emissive: 0xff4060, emissiveIntensity: 0, transparent: true, opacity: 0, shininess: 20, depthWrite: false });
  for (const s of [-1, 1]) {
    const g = new THREE.Group(); g.position.set(s * 3.2, 1.6, -.6); M.add(g);
    for (let i = 0; i < 34; i++) { const a = i * 2.399, r = .25 + (i % 7) * .12, y = 1.3 - i * .085; const b = new THREE.Mesh(new THREE.SphereGeometry(.32 + (i % 3) * .07, 14, 10), lungMat); b.position.set(Math.cos(a) * r * .9, y, Math.sin(a) * r * .7); g.add(b); }
    lungs.push(g);
  }

  // ---------- blood paths ----------
  const C = pts => new THREE.CatmullRomCurve3(pts, false, 'catmullrom', .4);
  // pulmonary circuit: vena cava -> RA -> RV -> pulmonary artery -> lung -> pulmonary vein -> LA
  const pulL = C([...vcPts, V(-.85, .85, .2), V(-.62, .25, .3), V(-.45, -.8, .35), V(-.3, -.3, .45), ...paPts.slice(1), ...paL.slice(1), V(-3.2, 1.0, -.6), ...pvL]);
  const pulR = C([...ivcPts, V(-.85, .85, .2), V(-.62, .25, .3), V(-.45, -.8, .35), V(-.3, -.3, .45), ...paPts.slice(1), ...paR.slice(1), V(3.2, 1.0, -.6), ...pvR]);
  // systemic: LA -> LV -> aorta -> body
  const sys = C([V(.8, .95, -.15), V(.66, .3, -.05), V(.55, -1.1, 0), V(.45, -.4, .05), ...aoPts.slice(1)]);
  const mk = r => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 10, 8), new THREE.MeshBasicMaterial({ color: BLUE, transparent: true, opacity: 0, depthWrite: false })); M.add(m); return m; };
  const cells = [];
  for (let i = 0; i < 70; i++) cells.push({ m: mk(.09), o: i / 70, path: i % 2 ? pulL : pulR, kind: 'pul' });
  for (let i = 0; i < 46; i++) cells.push({ m: mk(.1), o: i / 46, path: sys, kind: 'sys' });
  const cBlue = new THREE.Color(BLUE), cRed = new THREE.Color(RED), tmpC = new THREE.Color();
  // the turning point (blue -> red) on the pulmonary paths ~ in the lungs
  const lungU = .66;

  const shots = [
    [[0, .4, 15.5], [0, 1.0, 0]],       // hook: whole heart, below the stat
    [[0, .6, 15.0], [0, .5, 0]],        // two pumps
    [[-2.6, .8, 13.0], [-.5, .4, 0]],   // right side fill
    [[0, 2.0, 17.5], [0, 1.2, -.3]],    // lungs (wide)
    [[2.8, .5, 13.5], [.4, .6, 0]],     // left side + aorta
    [[.6, 2.4, 11.5], [0, .6, 0]],       // valves from above-front
    [[0, 1.0, 18.0], [0, .8, 0]],       // recap wide
  ];
  const cur = { p: V(), q: V() };
  let lastT = 0, flow = 0;

  function update(t, si, lt, sd) {
    const prev = shots[Math.max(0, si - 1)], now = shots[si];
    const k = si === 0 ? 1 : ease(lt / 1.3);
    cur.p.set(...prev[0].map((v, i) => lerp(v, now[0][i], k)));
    cur.q.set(...prev[1].map((v, i) => lerp(v, now[1][i], k)));
    const o = Math.sin(t * .18) * .1;
    camera.position.set(cur.p.x * Math.cos(o) - cur.p.z * Math.sin(o), cur.p.y, cur.p.z * Math.cos(o) + cur.p.x * Math.sin(o));
    camera.lookAt(cur.q);
    const dt = Math.max(0, Math.min(.1, t - lastT)); lastT = t;
    const focus = s => si === s ? 1 : 0;

    // heartbeat: ~70 bpm. atria squeeze first, then ventricles
    const ph = (t * 1.15) % 1;
    const atr = Math.exp(-Math.pow((ph - .08) / .06, 2));
    const ven = Math.exp(-Math.pow((ph - .3) / .09, 2));
    const beat = .55 * atr + ven;

    // cutaway: shell fades after the hook, comes back a little in the recap
    const xr = si === 0 ? ease((lt - 3.0) / 1.2) : si === 6 ? 1 - ease((lt - 1.0) / 1.2) * .55 : 1;
    shellMat.opacity = 1 - xr * .86; shellMat.depthWrite = shellMat.opacity > .9;
    corMat.opacity = shellMat.opacity;
    shell.scale.setScalar(1 - .035 * ven + .015 * atr);

    const vis = xr;
    const hiR = si === 2 ? 1 : 0, hiL = si === 4 ? 1 : 0, two = si === 1 ? 1 : 0;
    [[RA, atr, hiR], [RV, ven, hiR], [LA, atr, hiL], [LV, ven, hiL]].forEach(([m, sq, hi]) => {
      const s = 1 - .14 * sq; m.scale.set(m.userData.s.x * s, m.userData.s.y * s, m.userData.s.z * s);
      m.material.opacity = vis * (.55 + .3 * hi + .2 * two);
      m.material.emissiveIntensity = .15 + hi * (.45 + .25 * sq) + two * (.35 + .2 * Math.sin(t * 4));
    });
    septum.material.opacity = vis * (.35 + .5 * two);

    // vessels
    vMats.forEach((v, i) => {
      const lungV = i >= 4 ? 1 : 0;
      v.material.opacity = lungV ? vis * (si >= 3 ? .8 : .2) : .95 - vis * .4; v.material.depthWrite = v.material.opacity > .9;
      v.material.emissiveIntensity = .12 + (lungV && si === 3 ? .35 : 0) + (i === 2 && si === 4 ? .45 + .3 * ven : 0) + ((i === 0 || i === 1) && si === 2 ? .4 : 0);
    });
    // lungs breathe and appear from step 3
    const lv = si < 3 ? ease((si === 1 ? lt - .5 : -1) / 1) * .25 : 1;
    lungMat.opacity = vis * (si < 3 ? lv : .5 + focus(3) * .2);
    lungMat.emissiveIntensity = focus(3) * (.35 + .2 * Math.sin(t * 2.2));
    lungs.forEach((g, i) => { const b = 1 + .05 * Math.sin(t * 1.6 + i); g.scale.set(b, b, b); });

    // valves: AV valves open while atria push, close at ventricle squeeze; outlet valves the opposite
    const avOpen = 1 - ease((ph - .17) / .06) + ease((ph - .55) / .1);
    const slOpen = Math.min(1, Math.max(0, ease((ph - .22) / .05) - ease((ph - .45) / .06)));
    valves.forEach((v, i) => {
      const open = i < 2 ? Math.min(1, avOpen) : slOpen;
      v.flaps.forEach(({ p, s }) => { p.rotation.z = s * open * 1.25; });
    });
    valveMat.opacity = vis * (si === 5 ? 1 : .55);
    const snap = Math.exp(-Math.pow((ph - .2) / .025, 2)) + Math.exp(-Math.pow((ph - .46) / .025, 2));
    valveMat.emissiveIntensity = focus(5) * (.4 + 1.4 * snap);

    // blood cells: speed surges on each ventricle squeeze
    flow += dt * (.05 + .16 * ven);
    const showCells = si === 0 ? ease((lt - 3.2) / 1) : 1;
    cells.forEach(({ m, o: oo, path, kind }) => {
      const u = (flow + oo) % 1;
      m.position.copy(path.getPoint(u));
      if (kind === 'pul') { const red = Math.min(1, Math.max(0, (u - lungU) / .06)); tmpC.copy(cBlue).lerp(cRed, red); }
      else { const blue = Math.min(1, Math.max(0, (u - .9) / .1)); tmpC.copy(cRed).lerp(cBlue, blue * .6); }
      m.material.color.copy(tmpC);
      let a = showCells * Math.min(1, u * 10, (1 - u) * 10);
      if (si === 2) a *= kind === 'pul' && u < .45 ? 1 : .25;
      if (si === 3) a *= kind === 'pul' ? 1 : .25;
      if (si === 4) a *= kind === 'sys' ? 1 : .25;
      m.material.opacity = a;
      const s = 1 + (kind === 'sys' ? .3 * ven : .2 * ven); m.scale.setScalar(s);
    });
  }
  return { update };
}
