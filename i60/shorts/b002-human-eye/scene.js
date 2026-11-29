// Inside 60 — How Your Eye Works. Steps: 0 upside down, 1 cornea, 2 pupil/iris, 3 lens, 4 retina, 5 optic nerve + brain, 6 recap
// Eye looks to the left (-x). A tree stands on the left; its image lands upside down on the retina at the back (+x).
export async function setup({ THREE, scene, camera }) {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const lerp = (a, b, k) => a + (b - a) * k;
  const Mat = o => new THREE.MeshPhongMaterial({ shininess: 60, specular: 0x444444, ...o });
  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  scene.background = new THREE.Color(0x0e1426);
  scene.fog = new THREE.Fog(0x0e1426, 34, 70);
  scene.add(new THREE.HemisphereLight(0xeef4ff, 0x202838, 1.5));
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(-3, 8, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0x88aaff, 1.0); rim.position.set(6, 3, -6); scene.add(rim);
  const M = new THREE.Group(); scene.add(M);
  const R = 1.5;

  // ---------- tree (the thing we look at) ----------
  const mkTree = (glow) => {
    const g = new THREE.Group();
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(.14, .2, 1.0, 10), Mat({ color: 0x8a5a30, emissive: glow ? 0x603000 : 0 })); trunk.position.set(0, -.5, 0); g.add(trunk);
    const leaf = Mat({ color: 0x3ccf5a, emissive: glow ? 0x1a8030 : 0x0a2a10, shininess: 20 });
    [[.0, .3, .95], [.0, .9, .75], [0, 1.4, .5]].forEach(([x, y, r]) => { const c = new THREE.Mesh(new THREE.ConeGeometry(r, .9, 14), leaf); c.position.set(x, y, 0); g.add(c); });
    const star = new THREE.Mesh(new THREE.SphereGeometry(.16, 12, 8), Mat({ color: 0xffd23a, emissive: 0xffa000, emissiveIntensity: .8 })); star.position.y = 1.95; g.add(star);
    return g;
  };
  const TX = -6.5;
  const tree = mkTree(false); tree.position.set(TX, -.6, 0); M.add(tree); // spans y -1.6 .. 1.5
  const TOP = V(TX, 1.45, 0), BOT = V(TX, -1.5, 0);

  // ---------- eyeball (back half only, so we see inside) ----------
  const sclera = new THREE.Mesh(new THREE.SphereGeometry(R, 56, 40, Math.PI, Math.PI), Mat({ color: 0xf4f1ea, side: THREE.DoubleSide, shininess: 40 })); M.add(sclera);
  // front half: fades out after the hook
  const frontMat = Mat({ color: 0xf4f1ea, transparent: true, opacity: 1, shininess: 50 });
  const front = new THREE.Mesh(new THREE.SphereGeometry(R * 1.002, 56, 40, 0, Math.PI), frontMat); M.add(front);
  // veins on the outside of the front half
  const veinMat = Mat({ color: 0xd04040, transparent: true, opacity: .8 });
  for (let i = 0; i < 6; i++) { const a = .8 + i * .35, pts = []; for (let k = 0; k <= 8; k++) { const th = a + Math.sin(k + i) * .08, ph = .5 + k * .12; pts.push(V(Math.cos(th) * Math.sin(ph) * R * 1.01 + .0, Math.cos(ph) * R * 1.01 * (i % 2 ? 1 : -1), Math.sin(th) * Math.sin(ph) * R * 1.01)); } front.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 16, .018, 5), veinMat)); }
  // retina: inner back quarter
  const retMat = Mat({ color: 0xff7a4a, emissive: 0xff4020, emissiveIntensity: .15, side: THREE.DoubleSide, shininess: 30 });
  const retina = new THREE.Mesh(new THREE.SphereGeometry(R * .96, 48, 36, Math.PI, Math.PI / 2, .25, Math.PI - .5), retMat); M.add(retina);
  // cornea: clear dome on the front (pointing -x)
  const corneaMat = Mat({ color: 0xbfe6ff, transparent: true, opacity: .35, shininess: 120, specular: 0xffffff, emissive: 0x3aa8ff, emissiveIntensity: 0, depthWrite: false });
  const cornea = new THREE.Mesh(new THREE.SphereGeometry(.85, 40, 20, 0, Math.PI * 2, 0, .95), corneaMat); cornea.rotation.z = Math.PI / 2; cornea.position.set(-R + .62, 0, 0); M.add(cornea);
  // iris + pupil (ring rebuilt when the pupil size changes)
  const irisMat = Mat({ color: 0x3a7ad8, emissive: 0x1a3a80, emissiveIntensity: .2, side: THREE.DoubleSide, shininess: 30 });
  const iris = new THREE.Mesh(new THREE.RingGeometry(.3, .72, 48), irisMat); iris.rotation.y = Math.PI / 2; iris.position.set(-R + .22, 0, 0); M.add(iris);
  const irisLines = new THREE.Group(); irisLines.position.copy(iris.position); irisLines.rotation.y = Math.PI / 2; M.add(irisLines);
  const lineMat = new THREE.MeshBasicMaterial({ color: 0x9cc8ff, transparent: true, opacity: .5, side: THREE.DoubleSide });
  for (let i = 0; i < 28; i++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(.02, .3), lineMat); const a = i / 28 * Math.PI * 2; l.position.set(Math.cos(a) * .55, Math.sin(a) * .55, .005); l.rotation.z = a - Math.PI / 2; irisLines.add(l); }
  let pupilR = .3;
  const setPupil = r => { if (Math.abs(r - pupilR) < .004) return; pupilR = r; iris.geometry.dispose(); iris.geometry = new THREE.RingGeometry(r, .72, 48); irisLines.children.forEach(l => { const a = Math.atan2(l.position.y, l.position.x); const m = (r + .72) / 2; l.position.set(Math.cos(a) * m, Math.sin(a) * m, .005); l.scale.y = (.72 - r) / .3; }); };
  // lens
  const lensMat = Mat({ color: 0xdff4ff, transparent: true, opacity: .55, shininess: 140, specular: 0xffffff, emissive: 0x80c0ff, emissiveIntensity: .1, depthWrite: false });
  const lens = new THREE.Mesh(new THREE.SphereGeometry(.62, 40, 28), lensMat); lens.position.set(-R + .62, 0, 0); lens.scale.set(.42, 1, 1); M.add(lens);
  // ciliary muscles around the lens
  const cil = new THREE.Mesh(new THREE.TorusGeometry(.75, .07, 10, 40), Mat({ color: 0xd86060, emissive: 0x802020, emissiveIntensity: 0 })); cil.rotation.y = Math.PI / 2; cil.position.copy(lens.position); M.add(cil);

  // ---------- rods & cones on the retina ----------
  const cellMat = Mat({ color: 0xffe0a0, emissive: 0xffc040, emissiveIntensity: 0 });
  const coneMat = Mat({ color: 0xa0ffd0, emissive: 0x40ff90, emissiveIntensity: 0 });
  const cellsG = new THREE.Group(); M.add(cellsG);
  for (let i = 0; i < 160; i++) {
    const ph = Math.PI + (i * .618 % 1) * Math.PI / 2 * .95 + .03, th = .35 + (i * .377 % 1) * (Math.PI - .7);
    const p = V(-Math.cos(ph) * Math.sin(th), Math.cos(th), Math.sin(ph) * Math.sin(th));
    const cone = i % 5 === 0;
    const c = new THREE.Mesh(cone ? new THREE.ConeGeometry(.035, .12, 6) : new THREE.CylinderGeometry(.018, .018, .14, 5), cone ? coneMat : cellMat);
    c.position.copy(p.clone().multiplyScalar(R * .9)); c.lookAt(0, 0, 0); c.rotateX(Math.PI / 2); cellsG.add(c);
  }

  // ---------- light rays (top of tree -> bottom of retina and vice versa) ----------
  const cornP = V(-R - .15, 0, 0), lensP = V(-R + .62, 0, 0);
  const imgTop = V(R * .93, -.55, 0), imgBot = V(R * .93, .6, 0); // inverted
  const rayCurves = [
    [TOP, V(-R - .15, .28, 0), V(-R + .62, .12, 0), imgTop],
    [BOT, V(-R - .15, -.3, 0), V(-R + .62, -.13, 0), imgBot],
    [V(TX, 0, 0), cornP, lensP, V(R * .96, 0, 0)],
  ].map(p => new THREE.CatmullRomCurve3(p, false, 'catmullrom', .1));
  const rayMat = new THREE.MeshBasicMaterial({ color: 0xffe66a, transparent: true, opacity: 0, depthWrite: false });
  rayCurves.forEach(c => M.add(new THREE.Mesh(new THREE.TubeGeometry(c, 80, .025, 6), rayMat)));
  const photons = []; for (let i = 0; i < 36; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.07, 8, 6), new THREE.MeshBasicMaterial({ color: 0xfff2a0, transparent: true, opacity: 0, depthWrite: false })); M.add(m); photons.push({ m, c: rayCurves[i % 3], o: i / 36 }); }
  // the upside-down picture on the retina
  const img = mkTree(true); img.scale.setScalar(.36); img.rotation.z = Math.PI; img.position.set(R * .86, .0, -.25); img.rotation.y = -Math.PI / 2; M.add(img);
  const imgGlow = new THREE.Mesh(new THREE.CircleGeometry(.6, 32), new THREE.MeshBasicMaterial({ color: 0xffd070, transparent: true, opacity: 0, depthWrite: false })); imgGlow.position.set(R * .9, 0, -.2); imgGlow.rotation.y = -Math.PI / 2; M.add(imgGlow);

  // ---------- optic nerve + brain ----------
  const nerveC = new THREE.CatmullRomCurve3([V(R * .9, -.15, -.4), V(R + .8, -.35, -.5), V(3.4, -.2, -.6), V(4.6, .4, -.6)]);
  const nerveMat = Mat({ color: 0xffd8a0, emissive: 0xff9a30, emissiveIntensity: .1 });
  M.add(new THREE.Mesh(new THREE.TubeGeometry(nerveC, 50, .16, 12), nerveMat));
  const brain = new THREE.Group(); brain.position.set(5.6, .9, -.6); M.add(brain);
  const brainMat = Mat({ color: 0xf2a0b0, emissive: 0xff4080, emissiveIntensity: .05, shininess: 30 });
  for (let i = 0; i < 46; i++) { const a = i * 2.399, r = (i % 9) / 9; const b = new THREE.Mesh(new THREE.SphereGeometry(.42 + (i % 3) * .06, 14, 10), brainMat); b.position.set(Math.cos(a) * r * 1.3, (i % 5) * .22 - .3 + Math.sin(a * 1.7) * .15, Math.sin(a) * r * .9); brain.add(b); }
  const sig = []; for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.11, 10, 8), new THREE.MeshBasicMaterial({ color: 0x8affff, transparent: true, opacity: 0, depthWrite: false })); M.add(m); sig.push({ m, o: i / 14 }); }
  // the picture the brain "sees": upright tree in a glowing frame above the brain
  const seen = new THREE.Group(); seen.position.set(5.6, 3.2, -.4); M.add(seen);
  const frame = new THREE.Mesh(new THREE.PlaneGeometry(2.0, 2.1), new THREE.MeshBasicMaterial({ color: 0x8affff, transparent: true, opacity: 0, depthWrite: false })); seen.add(frame);
  const seenTree = mkTree(true); seenTree.scale.setScalar(.55); seenTree.position.set(0, -.25, .05); seen.add(seenTree);

  const shots = [
    [[-2.5, .4, 24.0], [-2.5, .4, 0]],    // hook: tree + eye
    [[-4.2, 1.2, 6.5], [-1.4, .1, 0]],    // cornea
    [[-4.3, .4, 1.0], [-1.3, 0, 0]],      // iris face-on
    [[-1.6, 1.4, 6.5], [-.8, 0, 0]],      // lens
    [[-.2, .6, 6.0], [.9, -.1, -.2]],     // retina
    [[3.4, 1.9, 22.0], [3.4, 1.7, -.3]],  // nerve + brain
    [[-.3, 1.2, 35.0], [-.3, 1.0, 0]],    // recap: everything
  ];
  const cur = { p: V(), q: V() };
  let lastT = 0, flow = 0;

  function update(t, si, lt) {
    const prev = shots[Math.max(0, si - 1)], now = shots[si];
    const k = si === 0 ? 1 : ease(lt / 1.3);
    cur.p.set(...prev[0].map((v, i) => lerp(v, now[0][i], k)));
    cur.q.set(...prev[1].map((v, i) => lerp(v, now[1][i], k)));
    const o = Math.sin(t * .17) * .06;
    camera.position.set(cur.p.x + Math.sin(o) * 1.2, cur.p.y, cur.p.z);
    camera.lookAt(cur.q);
    const dt = Math.max(0, Math.min(.1, t - lastT)); lastT = t;
    const focus = s => si === s ? 1 : 0;

    // cutaway after the first second of the hook
    const xr = si === 0 ? ease((lt - .9) / 1.0) : 1;
    frontMat.opacity = 1 - xr; front.visible = frontMat.opacity > .02; veinMat.opacity = .8 * (1 - xr);

    // light
    const lightOn = si === 0 ? ease((lt - 1.2) / .8) : 1;
    rayMat.opacity = lightOn * (si === 5 ? .25 : .6);
    flow += dt * .35;
    photons.forEach(({ m, c, o: oo }) => { const u = (flow + oo) % 1; m.position.copy(c.getPoint(u)); m.material.opacity = lightOn * (si === 5 ? .3 : .95) * Math.min(1, u * 10, (1 - u) * 10); });
    const imgOn = si === 0 ? ease((lt - 1.8) / .8) : 1;
    img.visible = imgOn > .02; { const q = .36 * Math.max(.02, imgOn); img.scale.set(q, q, q * .18); }
    imgGlow.material.opacity = imgOn * (.18 + .25 * (focus(0) + focus(4)) * (.6 + .4 * Math.sin(t * 5)));

    corneaMat.emissiveIntensity = focus(1) * (.5 + .25 * Math.sin(t * 5)); corneaMat.opacity = .35 + focus(1) * .25;
    // pupil: in step 2 it shrinks (bright) then opens (dark)
    let pr = .3;
    if (si === 2) { const c = Math.sin(Math.max(0, lt - 1.2) * 1.6); pr = .3 + .2 * c; }
    setPupil(pr);
    irisMat.emissiveIntensity = .2 + focus(2) * .4;
    // lens: fattens for near, flattens for far
    const lf = si === 3 ? .5 + .5 * Math.sin(Math.max(0, lt - 1.0) * 2.0) : .5;
    lens.scale.set(.32 + .22 * lf, 1, 1);
    lensMat.emissiveIntensity = .1 + focus(3) * (.5 + .2 * Math.sin(t * 4));
    cil.material.emissiveIntensity = focus(3) * (.3 + .5 * lf);
    // retina cells flicker
    const rc = focus(4) * ease((lt - .6) / .8) + focus(5) * .3 + focus(6) * .3;
    cellMat.emissiveIntensity = rc * (.6 + .4 * Math.sin(t * 9));
    coneMat.emissiveIntensity = rc * (.6 + .4 * Math.sin(t * 7 + 1));
    retMat.emissiveIntensity = .15 + focus(4) * .35;
    // nerve signals + brain
    const sOn = si >= 5 ? 1 : si === 4 ? ease((lt - 2) / 1) * .6 : 0;
    sig.forEach(({ m, o: oo }) => { const u = (t * .45 + oo) % 1; m.position.copy(nerveC.getPoint(u)); m.material.opacity = sOn * Math.min(1, u * 8, (1 - u) * 8); });
    nerveMat.emissiveIntensity = .1 + sOn * .4;
    brainMat.emissiveIntensity = .05 + (si >= 5 ? .35 + .2 * Math.sin(t * 4) : 0);
    brain.visible = si === 0 || si >= 4;
    tree.visible = si !== 2 && si !== 3;
    // the brain flips the picture: tree starts upside down, then turns upright
    const sv = si === 5 ? ease((lt - .8) / .6) : si === 6 ? 1 : 0;
    frame.material.opacity = sv * .18; seenTree.visible = sv > .02; seenTree.scale.setScalar(.55 * Math.max(.02, sv));
    const flip = si === 5 ? ease((lt - 2.2) / 1.2) : si === 6 ? 1 : 0;
    seenTree.rotation.z = Math.PI * (1 - flip);
    seenTree.position.y = flip > .5 ? -.25 : .25;
  }
  return { update };
}
