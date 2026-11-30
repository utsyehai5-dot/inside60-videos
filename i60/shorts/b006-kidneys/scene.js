// Inside 60 — How Your Kidneys Work. Steps: 0 hook, 1 nephrons, 2 filter (zoom), 3 too big, 4 take back, 5 waste out, 6 recap
export async function setup({ THREE, scene, camera }) {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const lerp = (a, b, k) => a + (b - a) * k;
  const Mat = o => new THREE.MeshPhongMaterial({ shininess: 60, specular: 0x444444, ...o });
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  const C3 = (pts, t = .5) => new THREE.CatmullRomCurve3(pts, false, 'catmullrom', t);
  let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const RED = 0xff2a3a, BLUE = 0x2f6bff, YEL = 0xffd23a;

  scene.background = new THREE.Color(0x0e1222);
  scene.fog = new THREE.Fog(0x0e1222, 24, 48);
  scene.add(new THREE.HemisphereLight(0xfff4f0, 0x283040, 1.5));
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(4, 8, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0x88aaff, 1.1); rim.position.set(-6, 3, -6); scene.add(rim);

  const K = new THREE.Group(); scene.add(K);
  // ---------- bean-shaped kidneys ----------
  const bean = new THREE.SphereGeometry(1, 64, 48); const bp = bean.attributes.position;
  for (let i = 0; i < bp.count; i++) { const x = bp.getX(i), y = bp.getY(i), z = bp.getZ(i); const dent = .45 * Math.exp(-y * y * 3) * Math.max(0, x) ; bp.setXYZ(i, x - dent * (x > 0 ? 1 : 0) * (1 - Math.abs(z) * .3), y, z); }
  bean.computeVertexNormals();
  const kMat = Mat({ color: 0xb23a48, emissive: 0x401018, emissiveIntensity: .3, shininess: 70, transparent: true, opacity: 1 });
  const kid = [];
  for (const s of [-1, 1]) { const m = new THREE.Mesh(bean, kMat); m.scale.set(.78, 1.3, .6); m.position.set(s * 1.55, .55 + (s < 0 ? .15 : 0), 0); m.rotation.set(0, s > 0 ? Math.PI : 0, -.18); K.add(m); kid.push(m); }
  const tube = (pts, r, c, ei = .15) => { const m = new THREE.Mesh(new THREE.TubeGeometry(C3(pts), 50, r, 12), Mat({ color: c, emissive: c, emissiveIntensity: ei, transparent: true, opacity: 1 })); K.add(m); return m; };
  const aorta = tube([V(-.25, 3.6, -.3), V(-.25, 0, -.3), V(-.25, -2.2, -.3)], .2, RED);
  const cava = tube([V(.3, 3.6, -.3), V(.3, 0, -.3), V(.3, -2.2, -.3)], .22, BLUE);
  const artL = [V(-.25, .7, -.3), V(-.7, .75, -.1), V(-1.05, .7, 0)], artR = [V(-.25, .6, -.3), V(.5, .45, -.4), V(1.05, .55, -.05)];
  const veinL = [V(-1.05, .45, .1), V(-.5, .35, -.05), V(.3, .35, -.3)], veinR = [V(1.05, .35, .1), V(.7, .3, -.1), V(.3, .3, -.3)];
  [artL, artR].forEach(p => tube(p, .1, RED)); [veinL, veinR].forEach(p => tube(p, .11, BLUE));
  const urL = [V(-1.05, .2, .2), V(-.9, -1.2, .3), V(-.45, -2.9, .3)], urR = [V(1.05, .1, .2), V(.9, -1.2, .3), V(.45, -2.9, .3)];
  const urMats = [tube(urL, .06, YEL, .2), tube(urR, .06, YEL, .2)];
  const blad = new THREE.Mesh(new THREE.SphereGeometry(.6, 32, 24), Mat({ color: 0xf0c060, emissive: 0x806010, emissiveIntensity: .2, transparent: true, opacity: .85 })); blad.scale.set(1.1, .85, .9); blad.position.set(0, -3.3, .3); K.add(blad);
  // blood + urine dots
  const kDots = [];
  const mkDot = (grp, r, c) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 8, 6), new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, depthWrite: false })); grp.add(m); return m; };
  const inL = C3([V(-.25, 3.6, -.3), ...artL]), inR = C3([V(-.25, 3.6, -.3), V(-.25, .7, -.3), ...artR.slice(1)]);
  const outL = C3([...veinL, V(.3, 3.6, -.3)]), outR = C3([...veinR, V(.3, 3.6, -.3)]);
  const uL = C3(urL), uR = C3(urR);
  for (let i = 0; i < 30; i++) kDots.push({ m: mkDot(K, .08, RED), c: i % 2 ? inL : inR, o: i / 30, sp: .22 });
  for (let i = 0; i < 24; i++) kDots.push({ m: mkDot(K, .08, 0x8aa8ff), c: i % 2 ? outL : outR, o: i / 24, sp: .2 });
  for (let i = 0; i < 14; i++) kDots.push({ m: mkDot(K, .055, 0xfff080), c: i % 2 ? uL : uR, o: i / 14, sp: .12, ur: 1 });
  // nephrons inside the left kidney (glowing specks)
  const nPts = []; while (nPts.length < 320) { const v = V(rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1); if (v.length() < .85 && v.x < .45) nPts.push(V(-1.55 - v.x * .78, .7 + v.y * 1.3, v.z * .6)); }
  const nMat = new THREE.PointsMaterial({ color: 0xffe27a, size: .08, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
  K.add(new THREE.Points(new THREE.BufferGeometry().setFromPoints(nPts), nMat));

  // ---------- nephron model (far to the side) ----------
  const N = new THREE.Group(); N.position.set(40, 0, 0); scene.add(N);
  const Cc = V(-1.1, 2.0, 0);
  const capsMat = Mat({ color: 0xffe9a8, emissive: 0xffc040, emissiveIntensity: .1, transparent: true, opacity: .35, side: THREE.DoubleSide, depthWrite: false, shininess: 90 });
  const caps = new THREE.Mesh(new THREE.SphereGeometry(.78, 32, 24), capsMat); caps.position.copy(Cc); N.add(caps);
  const knotPts = []; for (let i = 0; i <= 40; i++) { const a = i * .9, b = i * .37; knotPts.push(Cc.clone().add(V(Math.cos(a) * Math.cos(b) * .45, Math.sin(b * 1.3) * .42, Math.sin(a) * Math.cos(b) * .45))); }
  const aff = [V(-3.0, 3.4, 0), V(-2.2, 2.9, 0), V(-1.6, 2.4, 0), Cc.clone().add(V(-.3, .2, 0))];
  const eff = [Cc.clone().add(V(.3, .25, 0)), V(-.3, 2.7, .1), V(.4, 2.6, .5)];
  const tubPts = [Cc.clone().add(V(0, -.7, 0)), V(-.7, .9, 0), V(-1.4, .4, .1), V(-.7, -.1, 0), V(-.5, -1.4, 0), V(-.35, -2.6, 0), V(0, -3.0, 0), V(.35, -2.6, 0), V(.5, -1.3, 0), V(.6, -.1, 0), V(1.2, .4, .1), V(.7, .95, 0), V(1.3, 1.4, 0), V(1.9, 1.2, 0), V(2.1, 0, 0), V(2.1, -1.6, 0), V(2.1, -3.4, 0)];
  const tubCurve = C3(tubPts, .4);
  const capPts = tubPts.slice(1, 14).map(p => p.clone().add(V(.18, .1, .45)));
  const bloodCurve = C3([...aff, ...knotPts, ...eff, ...capPts, V(1.6, 2.4, .5), V(2.6, 3.2, .4)], .4);
  const nTube = (curve, r, c, ei, seg = 300) => { const m = new THREE.Mesh(new THREE.TubeGeometry(curve, seg, r, 10), Mat({ color: c, emissive: c, emissiveIntensity: ei, transparent: true, opacity: 1, shininess: 80 })); N.add(m); return m; };
  nTube(C3(aff), .14, RED, .2, 40);
  const knot = nTube(C3(knotPts), .08, 0xff4050, .2, 300);
  // capillary: red -> blue gradient
  const capCurve = C3([...eff, ...capPts, V(1.6, 2.4, .5), V(2.6, 3.2, .4)], .4);
  const cg = new THREE.TubeGeometry(capCurve, 300, .07, 8); const cols = []; const cp = cg.attributes.position; const tc = new THREE.Color(), cR = new THREE.Color(RED), cB = new THREE.Color(BLUE);
  for (let i = 0; i < cp.count; i++) { const k = Math.floor(i / 9) / 300; tc.copy(cR).lerp(cB, ease(k)); cols.push(tc.r, tc.g, tc.b); }
  cg.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
  const capMesh = new THREE.Mesh(cg, Mat({ vertexColors: true, emissive: 0x200010, shininess: 70, transparent: true, opacity: .9 })); N.add(capMesh);
  const tubMat = Mat({ color: 0xffe08a, emissive: 0xffb020, emissiveIntensity: .12, transparent: true, opacity: .55, shininess: 90, depthWrite: false });
  N.add(new THREE.Mesh(new THREE.TubeGeometry(tubCurve, 400, .17, 14), tubMat));
  // particles
  const rbc = []; for (let i = 0; i < 60; i++) rbc.push({ m: mkDot(N, .1, RED), o: i / 60 });
  const prot = []; for (let i = 0; i < 10; i++) prot.push({ m: mkDot(N, .09, 0xc070ff), o: rnd() });
  const fil = []; const FC = [0x6ff2ff, 0x6ff2ff, 0x6ff2ff, 0x7aff8a, 0xffe040];
  for (let i = 0; i < 90; i++) fil.push({ m: mkDot(N, .055, FC[i % 5]), kind: i % 5 < 3 ? 'w' : i % 5 === 3 ? 's' : 'x', o: rnd() });
  const back = []; for (let i = 0; i < 36; i++) { const u = .15 + rnd() * .55; back.push({ m: mkDot(N, .055, i % 3 === 0 ? 0x7aff8a : 0x6ff2ff), a: tubCurve.getPoint(u), b: capCurve.getPoint(Math.min(.95, .1 + (u - .1) * 1.05)), o: rnd() }); }
  const lastU = .8; // where the collecting duct starts

  const shots = [
    [[0, .6, 13.5], [0, -.3, 0]],         // hook
    [[-3.4, .8, 8.0], [-1.7, .6, 0]],     // nephrons in the kidney
    [[38.6, 2.5, 6.0], [39.0, 1.8, 0]],   // filter (glomerulus close)
    [[38.3, 2.2, 4.3], [38.9, 1.9, 0]],   // too big
    [[40.8, .4, 14.0], [40.4, .3, 0]],   // take back (whole nephron)
    [[42.6, -.8, 7.5], [41.5, -1.2, 0]],  // waste out (collecting duct)
    [[0, .8, 14.5], [0, -.3, 0]],         // recap
  ];
  const cur = { p: V(), q: V() };
  let lastT = 0, clock = 0;

  function update(t, si, lt, sd) {
    const prev = shots[Math.max(0, si - 1)], now = shots[si];
    const k = si === 0 ? 1 : ease(lt / 1.3);
    cur.p.set(...prev[0].map((v, i) => lerp(v, now[0][i], k)));
    cur.q.set(...prev[1].map((v, i) => lerp(v, now[1][i], k)));
    const o = Math.sin(t * .2) * .12, cx = cur.q.x;
    camera.position.set(cx + (cur.p.x - cx) * Math.cos(o) - cur.p.z * Math.sin(o), cur.p.y, cur.p.z * Math.cos(o) + (cur.p.x - cx) * Math.sin(o));
    camera.lookAt(cur.q);
    const dt = Math.max(0, Math.min(.1, t - lastT)); lastT = t; clock += dt;

    // kidney view
    const see = si === 1 ? ease((lt - .4) / 1) : 0;
    kMat.opacity = 1 - .75 * see; kMat.depthWrite = kMat.opacity > .9;
    kMat.emissiveIntensity = .3 + (si === 0 ? .25 + .15 * Math.sin(t * 3) : 0);
    nMat.opacity = see * (.8 + .2 * Math.sin(t * 8));
    urMats.forEach(m => m.material.emissiveIntensity = .2 + (si === 6 ? .3 : 0));
    kDots.forEach(({ m, c, o: oo, sp, ur }) => { const u = (clock * sp + oo) % 1; m.position.copy(c.getPoint(u)); m.material.opacity = Math.min(1, u * 8, (1 - u) * 8) * (ur ? 1 : .95); });

    // nephron
    const pulse = .5 + .5 * Math.sin(t * 6);
    knot.material.emissiveIntensity = .2 + (si === 2 ? .35 + .25 * pulse : 0);
    capsMat.emissiveIntensity = .1 + (si === 2 ? .3 : 0);
    tubMat.emissiveIntensity = .12 + (si === 4 ? .25 : 0) + (si === 5 ? .15 : 0);
    rbc.forEach(({ m, o: oo }) => { const u = (clock * .045 + oo) % 1; m.position.copy(bloodCurve.getPoint(u)); m.scale.setScalar(si === 3 ? 1.25 : 1); m.material.opacity = Math.min(1, u * 15, (1 - u) * 15); });
    prot.forEach(({ m, o: oo }, i) => { const a = t * 1.3 + oo * 20; m.position.copy(Cc).add(V(Math.cos(a) * .38, Math.sin(a * 1.4) * .3, Math.sin(a) * .38)); m.material.opacity = si === 3 ? 1 : si === 2 ? .5 : .3; m.scale.setScalar(si === 3 ? 1.6 : 1); });
    // filtrate: from the knot through the capsule wall into the tubule; water + sugar leave mid-way, waste continues
    fil.forEach(({ m, kind, o: oo }) => {
      const ph = (clock * .07 + oo) % 1;
      let a = 1;
      if (ph < .12) { const kk = ph / .12; const kp = knotPts[Math.floor(oo * 40)]; m.position.copy(kp).lerp(tubCurve.getPoint(0), kk); }
      else { const u = (ph - .12) / .88; m.position.copy(tubCurve.getPoint(u)); if (kind !== 'x' && u > .55) a = Math.max(0, 1 - (u - .55) / .1); if (kind === 'x' && u > lastU) m.scale.setScalar(si === 5 ? 1.6 : 1.2); else m.scale.setScalar(1); }
      m.material.opacity = a * (si >= 2 && si <= 5 ? 1 : .6);
    });
    back.forEach(({ m, a, b, o: oo }) => { const u = (clock * .5 + oo) % 1; m.position.copy(a).lerp(b, u); m.material.opacity = (si === 4 ? 1 : 0) * Math.min(1, u * 5, (1 - u) * 5); });
  }
  return { update };
}
