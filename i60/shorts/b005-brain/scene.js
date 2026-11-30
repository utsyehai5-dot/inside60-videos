// Inside 60 — How Your Brain Works. Steps: 0 hook, 1 neurons, 2 spark (neuron zoom), 3 synapse (close zoom), 4 speed, 5 regions, 6 recap
// Brain seen from the left side: front (forehead) = +x (viewer's right), back = -x.
export async function setup({ THREE, scene, camera }) {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const lerp = (a, b, k) => a + (b - a) * k;
  const Mat = o => new THREE.MeshPhongMaterial({ shininess: 60, specular: 0x444444, ...o });
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

  scene.background = new THREE.Color(0x0c0f22);
  scene.fog = new THREE.Fog(0x0c0f22, 22, 46);
  scene.add(new THREE.HemisphereLight(0xf8f4ff, 0x282040, 1.5));
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(4, 8, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0x9a88ff, 1.2); rim.position.set(-6, 3, -6); scene.add(rim);

  const B = new THREE.Group(); scene.add(B);
  // ---------- brain hemispheres with folds ----------
  const geo = new THREE.SphereGeometry(1, 128, 96);
  const p = geo.attributes.position, n = V();
  for (let i = 0; i < p.count; i++) {
    n.set(p.getX(i), p.getY(i), p.getZ(i)).normalize();
    const f = Math.sin(9 * n.x + 3 * Math.sin(6 * n.y)) * Math.sin(8 * n.y + 2.5 * Math.sin(7 * n.z)) + .5 * Math.sin(13 * n.z + 4 * n.x);
    const d = 1 + .055 * (1 - Math.abs(f)) - .02;
    p.setXYZ(i, n.x * d, n.y * d * (n.y < 0 ? .8 : 1), n.z * d);
  }
  geo.computeVertexNormals();
  // region colors (frontal = +x yellow, occipital = -x blue), mixed into the base pink by "reg"
  const base = new THREE.Color(0xf2a6b4), cF = new THREE.Color(0xffc83a), cO = new THREE.Color(0x4a8cff), tc = new THREE.Color();
  const wF = [], wO = [];
  for (let i = 0; i < p.count; i++) { const x = p.getX(i); wF.push(Math.min(1, Math.max(0, (x - .35) / .3))); wO.push(Math.min(1, Math.max(0, (-x - .45) / .25))); }
  const colAttr = new THREE.Float32BufferAttribute(new Float32Array(p.count * 3), 3); geo.setAttribute('color', colAttr);
  let lastReg = -1;
  const setReg = r => {
    if (Math.abs(r - lastReg) < .01) return; lastReg = r;
    for (let i = 0; i < p.count; i++) { tc.copy(base); tc.lerp(cF, wF[i] * r); tc.lerp(cO, wO[i] * r); colAttr.setXYZ(i, tc.r, tc.g, tc.b); }
    colAttr.needsUpdate = true;
  };
  setReg(0);
  const brainMat = Mat({ vertexColors: true, emissive: 0x501830, emissiveIntensity: .25, shininess: 35, transparent: true, opacity: 1 });
  for (const s of [-1, 1]) { const h = new THREE.Mesh(geo, brainMat); h.scale.set(1.45, 1.05, .72); h.position.set(0, .1, s * .4); B.add(h); }
  const cbl = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), Mat({ color: 0xe48aa0, emissive: 0x401020, shininess: 30, transparent: true, opacity: 1 }));
  cbl.scale.set(.58, .36, .9); cbl.position.set(-.85, -.72, 0); B.add(cbl);
  const stem = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V(-.2, -.5, 0), V(-.32, -1.05, 0), V(-.42, -1.6, 0)]), 20, .17, 12), cbl.material); B.add(stem);

  // ---------- neurons inside (points) + racing pulses ----------
  const pts = [];
  while (pts.length < 260) { const v = V(rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1); if (v.length() < .92) pts.push(V(v.x * 1.4, v.y * .95 + .1, v.z * 1.05)); }
  const pg = new THREE.BufferGeometry().setFromPoints(pts);
  const pMat = new THREE.PointsMaterial({ color: 0x9ff0ff, size: .09, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
  B.add(new THREE.Points(pg, pMat));
  const linkPairs = [];
  for (let i = 0; i < 160; i++) { const a = pts[i]; let bb = pts[(i * 7 + 3) % pts.length]; let best = 9; for (let j = 0; j < 30; j++) { const c = pts[Math.floor(rnd() * pts.length)]; const d = c.distanceTo(a); if (d > .25 && d < best) { best = d; bb = c; } } linkPairs.push(a, bb); }
  const lMat = new THREE.LineBasicMaterial({ color: 0x7fd0ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
  B.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(linkPairs), lMat));
  const pulses = [];
  for (let i = 0; i < 70; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.05, 8, 6), new THREE.MeshBasicMaterial({ color: 0xfff6a0, transparent: true, opacity: 0, depthWrite: false })); B.add(m); pulses.push({ m, a: linkPairs[(i * 2) % linkPairs.length], b: linkPairs[(i * 2 + 1) % linkPairs.length], o: rnd() }); }

  // ---------- big neuron model (far to the side), vertical: cell body on top, axon going down ----------
  const N = new THREE.Group(); N.position.set(40, 0, 0); N.scale.setScalar(.75); scene.add(N);
  const cellMat = Mat({ color: 0x8a7bff, emissive: 0x4030c0, emissiveIntensity: .25, shininess: 80 });
  const soma = new THREE.Mesh(new THREE.IcosahedronGeometry(.55, 4), cellMat); soma.position.set(-.2, 2.5, 0); N.add(soma);
  for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2 + .3; const s0 = soma.position; const d1 = V(Math.cos(a), Math.sin(a) * .9 + .25, (rnd() - .5) * .6).normalize();
    N.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([s0.clone().addScaledVector(d1, .4), s0.clone().addScaledVector(d1, 1.0).add(V(0, .1, 0)), s0.clone().addScaledVector(d1.clone().applyAxisAngle(V(0, 0, 1), .4), 1.6)]), 16, .07, 8), cellMat)); }
  const axonCurve = new THREE.CatmullRomCurve3([V(-.2, 2.0, 0), V(.2, 1.0, .1), V(-.1, 0, 0), V(.2, -1.0, -.1), V(0, -1.8, 0)]);
  N.add(new THREE.Mesh(new THREE.TubeGeometry(axonCurve, 80, .08, 10), cellMat));
  const myMat = Mat({ color: 0xfff0d8, emissive: 0x403020, shininess: 50 });
  for (let i = 0; i < 6; i++) { const u0 = .06 + i * .155, u1 = u0 + .12; const sub = []; for (let k = 0; k <= 8; k++) sub.push(axonCurve.getPoint(lerp(u0, u1, k / 8))); N.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(sub), 16, .17, 12), myMat)); }
  // receiving cell below, terminal knobs touching it across a small gap
  const recv = new THREE.Mesh(new THREE.IcosahedronGeometry(.6, 4), Mat({ color: 0x4fd8c0, emissive: 0x108070, emissiveIntensity: .25, shininess: 80 })); recv.position.set(.1, -3.4, 0); N.add(recv);
  const axEnd = V(0, -1.8, 0), knobs = [], gapEnds = [], termCurves = [];
  [[-.7, .7, .15], [0, 1, 0], [.7, .7, -.15]].forEach(([dx, dy, dz]) => {
    const dir = V(dx, dy, dz).normalize(); const gEnd = recv.position.clone().addScaledVector(dir, .6); const kp = recv.position.clone().addScaledVector(dir, .6 + .14 + .16);
    const c = new THREE.CatmullRomCurve3([axEnd, axEnd.clone().lerp(kp, .5).add(V(dx * .2, 0, 0)), kp]); termCurves.push(c);
    N.add(new THREE.Mesh(new THREE.TubeGeometry(c, 20, .05, 8), cellMat));
    const k = new THREE.Mesh(new THREE.SphereGeometry(.14, 20, 14), Mat({ color: 0xb0a0ff, emissive: 0x6040ff, emissiveIntensity: .3, shininess: 90 })); k.position.copy(kp); N.add(k); knobs.push(k); gapEnds.push(gEnd);
  });
  const spark = new THREE.Mesh(new THREE.SphereGeometry(.16, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff27a, transparent: true, opacity: 0, depthWrite: false })); N.add(spark);
  const halo = new THREE.Mesh(new THREE.SphereGeometry(.32, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffe040, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); N.add(halo);
  const ves = [];
  for (let i = 0; i < 36; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.025, 8, 6), new THREE.MeshBasicMaterial({ color: 0x7affb0, transparent: true, opacity: 0, depthWrite: false })); N.add(m); const ki = i % 3; ves.push({ m, a: knobs[ki].position.clone().lerp(gapEnds[ki], .45).add(V((rnd() - .5) * .14, 0, (rnd() - .5) * .14)), b: gapEnds[ki].clone().add(V((rnd() - .5) * .16, 0, (rnd() - .5) * .16)), o: rnd() }); }
  const fullPath = new THREE.CatmullRomCurve3([soma.position.clone(), ...axonCurve.points, ...termCurves[1].points.slice(1)]);

  const shots = [
    [[0, .4, 9.8], [0, -.2, 0]],          // hook
    [[2.0, 1.0, 8.6], [0, -.1, 0]],       // neurons
    [[41.2, .2, 11.5], [40, -.6, 0]],      // spark
    [[40.7, -1.75, 2.0], [40.08, -1.98, 0]], // synapse close-up
    [[-1.5, .6, 9.5], [0, -.1, 0]],       // speed
    [[0, .4, 9.6], [0, -.2, 0]],          // regions
    [[0, .8, 11.0], [0, -.1, 0]],         // recap
  ];
  const cur = { p: V(), q: V() };
  let lastT = 0, clock = 0;

  function update(t, si, lt, sd) {
    const prev = shots[Math.max(0, si - 1)], now = shots[si];
    const k = si === 0 ? 1 : ease(lt / 1.3);
    cur.p.set(...prev[0].map((v, i) => lerp(v, now[0][i], k)));
    cur.q.set(...prev[1].map((v, i) => lerp(v, now[1][i], k)));
    const o = Math.sin(t * .22) * .14, cx = cur.q.x;
    camera.position.set(cx + (cur.p.x - cx) * Math.cos(o) - cur.p.z * Math.sin(o), cur.p.y, cur.p.z * Math.cos(o) + (cur.p.x - cx) * Math.sin(o));
    camera.lookAt(cur.q);
    const dt = Math.max(0, Math.min(.1, t - lastT)); lastT = t; clock += dt;

    B.rotation.y = Math.sin(t * .3) * .12;
    // see-through during neurons/speed, solid otherwise
    const see = si === 1 ? ease((lt - .3) / 1) : si === 4 ? ease((lt - .2) / .8) : si === 2 ? 1 - ease(lt / .6) : si === 5 ? 1 - ease(lt / .6) : 0;
    brainMat.opacity = 1 - .78 * see; brainMat.depthWrite = brainMat.opacity > .9; cbl.material.opacity = brainMat.opacity;
    brainMat.emissiveIntensity = .25 + (si === 0 ? .25 + .2 * Math.sin(t * 3) : 0);
    pMat.opacity = see * (.75 + .25 * Math.sin(t * 9)); pMat.size = .09 + .03 * Math.sin(t * 7);
    lMat.opacity = see * (si === 4 ? .45 : .2);
    const sp = si === 4 ? 1.6 : .35;
    pulses.forEach(({ m, a, b, o: oo }) => { const u = (clock * sp + oo) % 1; m.position.copy(a).lerp(b, u); m.material.opacity = see * Math.min(1, u * 5, (1 - u) * 5); m.scale.setScalar(si === 4 ? 1.6 : 1); });
    // regions
    setReg(si === 5 ? ease((lt - .4) / 1.0) : si === 6 ? 1 - ease(lt / .8) : 0);

    // neuron: a spark runs from the cell body down the axon to a terminal
    const fire = si === 2 ? Math.min(1, Math.max(0, (lt - 1.0) / 2.2)) : si === 3 ? 1 : ((t * .4) % 1);
    spark.position.copy(fullPath.getPoint(Math.min(.999, fire)));
    const sv = si === 2 ? (fire < 1 ? 1 : .3) : si === 3 ? 0 : .6;
    spark.material.opacity = sv; halo.position.copy(spark.position); halo.material.opacity = sv * (.35 + .2 * Math.sin(t * 12));
    cellMat.emissiveIntensity = .25 + (si === 2 ? .2 : 0) + (si === 0 ? 0 : .1 * Math.exp(-Math.pow((fire - .1) / .1, 2)));
    knobs.forEach((kk, i) => { kk.material.emissiveIntensity = .3 + (si === 3 ? .5 + .3 * Math.sin(t * 6 + i) : 0); });
    ves.forEach(({ m, a, b, o: oo }) => { const u = (clock * .55 + oo) % 1; m.position.copy(a).lerp(b, u); m.material.opacity = (si === 3 ? 1 : si === 2 ? .4 : 0) * Math.min(1, u * 5, (1 - u) * 5); });
    recv.material.emissiveIntensity = .25 + (si === 3 ? .3 + .25 * Math.sin(t * 5) : 0);
  }
  return { update };
}
