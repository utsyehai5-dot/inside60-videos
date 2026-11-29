// Inside 60 — How Your Stomach Works. Steps: 0 acid hook, 1 swallow + sphincter, 2 churn waves, 3 acid + pepsin, 4 mucus shield + new lining, 5 pylorus release, 6 recap
export async function setup({ THREE, scene, camera }) {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const lerp = (a, b, k) => a + (b - a) * k;
  const Mat = o => new THREE.MeshPhongMaterial({ shininess: 60, specular: 0x444444, ...o });
  const V = (x, y, z) => new THREE.Vector3(x, y, z);

  scene.background = new THREE.Color(0x160f1e);
  scene.fog = new THREE.Fog(0x160f1e, 26, 52);
  scene.add(new THREE.HemisphereLight(0xfff0f0, 0x2a1828, 1.5));
  const key = new THREE.DirectionalLight(0xffffff, 2.0); key.position.set(4, 8, 9); scene.add(key);
  const rim = new THREE.DirectionalLight(0xff9a88, 1.1); rim.position.set(-6, 3, -6); scene.add(rim);
  const M = new THREE.Group(); scene.add(M); M.position.y = .3;

  // ---------- the J-shaped path: esophagus -> stomach -> pylorus -> duodenum ----------
  const path = new THREE.CatmullRomCurve3([
    V(-.2, 5.6, 0), V(-.35, 3.6, 0), V(-.55, 2.3, 0), V(-.9, 1.0, 0), V(-.75, -.4, 0), V(.1, -1.3, 0),
    V(1.2, -1.25, 0), V(1.95, -.55, 0), V(2.3, .15, 0), V(2.85, .2, 0), V(3.0, -.8, 0), V(2.8, -2.6, 0)], false, 'catmullrom', .5);
  const U_CARDIA = .2, U_PYL = .7;
  const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const baseR = u => {
    let r = .28;
    r += smooth(.17, .32, u) * 1.25;            // stomach body opens
    r -= smooth(.5, .66, u) * .85;              // antrum narrows
    r -= smooth(.66, .7, u) * .45;              // pylorus
    r += smooth(.72, .76, u) * .12;             // duodenum
    return Math.max(.2, r);
  };
  let wave = { pos: -1, amp: 0, lesClose: 0, pylOpen: 0 };
  const R = u => {
    let r = baseR(u);
    r *= 1 - wave.amp * .22 * Math.exp(-Math.pow((u - wave.pos) / .045, 2));
    r *= 1 - wave.lesClose * .55 * Math.exp(-Math.pow((u - U_CARDIA + .03) / .02, 2));
    r *= 1 - (1 - wave.pylOpen) * .5 * Math.exp(-Math.pow((u - U_PYL) / .015, 2));
    return r;
  };
  const TS = 150, RS = 36;
  const frames = path.computeFrenetFrames(TS, false);
  const mkTube = (scale, a0, a1) => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array((TS + 1) * (RS + 1) * 3), uv = new Float32Array((TS + 1) * (RS + 1) * 2), idx = [];
    for (let i = 0; i <= TS; i++) for (let j = 0; j <= RS; j++) { uv.set([i / TS * 8, j / RS], (i * (RS + 1) + j) * 2); }
    for (let i = 0; i < TS; i++) for (let j = 0; j < RS; j++) { const a = i * (RS + 1) + j, b = a + RS + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
    g.setIndex(idx); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.userData = { scale, a0, a1 };
    return g;
  };
  const P = V(), N = V(), B = V(), tmp = V();
  const fillTube = g => {
    const { scale, a0, a1 } = g.userData, pos = g.attributes.position.array;
    for (let i = 0; i <= TS; i++) {
      const u = i / TS; path.getPointAt(u, P);
      const r = R(u) * scale;
      // keep the cross-section in the picture plane: N = in-plane normal, B = z
      const tg = path.getTangentAt(u); N.set(-tg.y, tg.x, 0).normalize(); B.set(0, 0, 1);
      for (let j = 0; j <= RS; j++) {
        const a = a0 + (a1 - a0) * j / RS;
        tmp.copy(P).addScaledVector(N, Math.cos(a) * r).addScaledVector(B, Math.sin(a) * r * .8);
        pos.set([tmp.x, tmp.y, tmp.z], (i * (RS + 1) + j) * 3);
      }
    }
    g.attributes.position.needsUpdate = true; g.computeVertexNormals();
  };
  // rugae (folds) texture for the inner wall
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 128; const cx = cv.getContext('2d');
  cx.fillStyle = '#e0607a'; cx.fillRect(0, 0, 256, 128);
  for (let k = 0; k < 9; k++) { cx.strokeStyle = k % 2 ? '#b8405a' : '#ff8fa0'; cx.lineWidth = 5; cx.beginPath(); for (let x = 0; x <= 256; x += 8) { const y = k * 14 + 6 + Math.sin(x * .06 + k) * 5; x ? cx.lineTo(x, y) : cx.moveTo(x, y); } cx.stroke(); }
  const rug = new THREE.CanvasTexture(cv); rug.wrapS = rug.wrapT = THREE.RepeatWrapping;
  // back half (inside visible), front half (fades for the cutaway), mucus layer
  const backG = mkTube(1, Math.PI, 2 * Math.PI), frontG = mkTube(1.005, 0, Math.PI), mucG = mkTube(.9, Math.PI, 2 * Math.PI);
  const backMat = Mat({ color: 0xffffff, map: rug, side: THREE.DoubleSide, shininess: 80, specular: 0x664444, emissive: 0x401018, emissiveIntensity: .3 });
  const frontMat = Mat({ color: 0xe8788a, shininess: 70, specular: 0x886666, transparent: true, opacity: 1, side: THREE.DoubleSide });
  const mucMat = Mat({ color: 0xbfe6ff, emissive: 0x60b0ff, emissiveIntensity: 0, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, shininess: 120, specular: 0xffffff });
  const back = new THREE.Mesh(backG, backMat), front = new THREE.Mesh(frontG, frontMat), muc = new THREE.Mesh(mucG, mucMat);
  M.add(back, front, muc);
  // fundus bulge (top-left dome)
  const fundus = new THREE.Mesh(new THREE.SphereGeometry(1.05, 40, 28, Math.PI, Math.PI), backMat); fundus.position.set(-1.25, 2.0, 0); fundus.scale.set(1, .85, .8); M.add(fundus);
  const fundusF = new THREE.Mesh(new THREE.SphereGeometry(1.055, 40, 28, 0, Math.PI), frontMat); fundusF.position.copy(fundus.position); fundusF.scale.copy(fundus.scale); M.add(fundusF);
  // muscle-fiber stripes on the outside (visible in hook)
  const fibMat = Mat({ color: 0xff9aa8, transparent: true, opacity: .6 });
  const fibers = new THREE.Group(); M.add(fibers);
  for (let k = 0; k < 9; k++) { const pts = []; for (let i = 0; i <= 20; i++) { const u = .22 + i / 20 * .42; path.getPointAt(u, P); const tg = path.getTangentAt(u); N.set(-tg.y, tg.x, 0).normalize(); const a = .25 + k * .3; pts.push(P.clone().addScaledVector(N, Math.cos(a) * baseR(u) * 1.02).add(V(0, 0, Math.sin(a) * baseR(u) * .82))); } fibers.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 30, .025, 5), fibMat)); }
  // sphincter rings
  const ringMat = c => Mat({ color: c, emissive: c, emissiveIntensity: 0 });
  const les = new THREE.Mesh(new THREE.TorusGeometry(1, .09, 10, 32), ringMat(0xffb040)); M.add(les);
  const pyl = new THREE.Mesh(new THREE.TorusGeometry(1, .09, 10, 32), ringMat(0xffb040)); M.add(pyl);
  const placeRing = (m, u) => { path.getPointAt(u, P); const tg = path.getTangentAt(u); m.position.copy(P); m.quaternion.setFromUnitVectors(V(0, 0, 1), tg); const r = R(u) * 1.06; m.scale.set(r, r * .8 / 1, r); };

  // ---------- contents ----------
  const insideU = [.3, .58];
  const foodMats = [0xd8a040, 0x70c050, 0xc05030, 0xf0d080].map(c => Mat({ color: c, shininess: 20 }));
  const food = []; for (let i = 0; i < 26; i++) { const m = new THREE.Mesh(new THREE.DodecahedronGeometry(.12 + (i % 3) * .04), foodMats[i % 4]); M.add(m); food.push({ m, o: i / 26, a: i * 2.4, rr: .2 + (i % 5) * .13 }); }
  const soupMat = Mat({ color: 0xd8b060, emissive: 0x806020, emissiveIntensity: .25, transparent: true, opacity: 0, shininess: 30, specular: 0x333333, depthWrite: false });
  const soup = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), soupMat); soup.position.set(-.35, -.35, -.05); soup.scale.set(1.05, .7, .7); M.add(soup);
  const acid = []; for (let i = 0; i < 46; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.06 + (i % 3) * .025, 8, 6), new THREE.MeshBasicMaterial({ color: 0x8aff4a, transparent: true, opacity: 0, depthWrite: false })); M.add(m); acid.push({ m, u: insideU[0] + (i * .618 % 1) * (insideU[1] - insideU[0]), a: Math.PI + (i * .37 % 1) * Math.PI, o: i / 46 }); }
  const pepMat = Mat({ color: 0xb070ff, emissive: 0x7030ff, emissiveIntensity: .6 });
  const pep = []; for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.TorusGeometry(.11, .045, 8, 16, Math.PI * 1.6), pepMat); M.add(m); pep.push({ m, o: i / 14, a: i * 1.9 }); }
  const sparkMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false });
  const sparks = []; for (let i = 0; i < 40; i++) { const m = new THREE.Mesh(new THREE.OctahedronGeometry(.07), sparkMat); M.add(m); sparks.push({ m, u: .25 + (i * .618 % 1) * .38, a: Math.PI + .3 + (i * .41 % 1) * (Math.PI - .6) }); }
  const drops = []; for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(.12, 10, 8), soupMat.clone()); M.add(m); drops.push({ m, o: i / 12 }); }

  const onWall = (u, a, s, out) => { path.getPointAt(u, out); const tg = path.getTangentAt(u); N.set(-tg.y, tg.x, 0).normalize(); const r = R(u) * s; return out.addScaledVector(N, Math.cos(a) * r).add(V(0, 0, Math.sin(a) * r * .8)); };

  const shots = [
    [[1.6, .8, 17.0], [.9, 1.0, 0]],     // hook: whole stomach
    [[-2.2, 3.2, 12.0], [-.4, 2.2, 0]],  // esophagus + LES
    [[.4, .2, 12.5], [.0, .1, 0]],       // churn
    [[-1.8, .4, 10.0], [-.4, .2, 0]],    // acid + pepsin close
    [[1.4, 1.4, 9.5], [-.2, .5, -.3]],   // wall / mucus close
    [[3.2, -.2, 8.5], [1.9, -.6, 0]],    // pylorus
    [[1.2, 1.0, 18.0], [.9, 1.0, 0]],    // recap
  ];
  const cur = { p: V(), q: V() };
  let lastT = 0, swallow = 0;

  function update(t, si, lt) {
    const prev = shots[Math.max(0, si - 1)], now = shots[si];
    const k = si === 0 ? 1 : ease(lt / 1.3);
    cur.p.set(...prev[0].map((v, i) => lerp(v, now[0][i], k)));
    cur.q.set(...prev[1].map((v, i) => lerp(v, now[1][i], k)));
    const o = Math.sin(t * .17) * .08;
    camera.position.set(cur.p.x + Math.sin(o) * 1.5, cur.p.y, cur.p.z);
    camera.lookAt(cur.q.x, cur.q.y + M.position.y, cur.q.z);
    const dt = Math.max(0, Math.min(.1, t - lastT)); lastT = t;
    const focus = s => si === s ? 1 : 0;

    // muscle waves: always gentle, strong in step 2 (about 3 per minute in real life; sped up here)
    const wp = (t * (si === 2 ? .45 : .25)) % 1;
    wave.pos = lerp(.26, .7, wp); wave.amp = si === 2 ? 1 : si === 0 ? .35 : .45;
    wave.lesClose = si === 1 ? ease((lt - 2.0) / .5) : si === 0 ? 1 : 1;
    if (si === 1 && lt < 2.0) wave.lesClose = 0;
    wave.pylOpen = si === 5 ? (Math.sin(lt * 3.2) > .2 ? 1 : 0) * ease((lt - .8) / .3) : 0;
    fillTube(backG); fillTube(frontG); fillTube(mucG);
    placeRing(les, U_CARDIA - .03); placeRing(pyl, U_PYL);
    les.material.emissiveIntensity = focus(1) * (.5 + .4 * wave.lesClose);
    pyl.material.emissiveIntensity = focus(5) * (.5 + .5 * wave.pylOpen);
    fundus.scale.setScalar(1); fundus.scale.set(1 + .03 * Math.sin(t * 2), .85, .8); fundusF.scale.copy(fundus.scale);

    // cutaway after the hook
    const xr = si === 0 ? ease((lt - 2.4) / 1.2) : si === 6 ? 1 - ease((lt - 1.0) / 1.2) * .6 : 1;
    frontMat.opacity = 1 - xr * .9; frontMat.depthWrite = frontMat.opacity > .9;
    fibMat.opacity = .6 * (1 - xr) + focus(2) * .5; fibMat.emissive = fibMat.emissive || new THREE.Color();
    fibMat.emissive.setHex(0xff3050); fibMat.emissiveIntensity = focus(2) * .6;
    backMat.emissiveIntensity = .3 + focus(0) * .25 * (.6 + .4 * Math.sin(t * 4));

    // food: falls down the esophagus in step 1, then tumbles in the stomach
    if (si >= 1) swallow = Math.min(1, swallow + dt * .45);
    const mash = si >= 2 ? (si === 2 ? ease(lt / 4) * .6 : si === 3 ? .6 + ease(lt / 4) * .35 : .95) : 0;
    food.forEach(({ m, o: oo, a, rr }, i) => {
      if (si === 0) { m.visible = false; return; }
      m.visible = true;
      const arrive = Math.min(1, Math.max(0, swallow * 1.8 - oo * .8));
      if (arrive < 1) { const u = lerp(0, .3, arrive); path.getPointAt(u, P); m.position.copy(P); m.position.x += Math.sin(a) * .08; }
      else { const ang = a + t * (.6 + wave.amp * .5); const c = V(-.45, -.25, 0); m.position.set(c.x + Math.cos(ang) * rr * 2.2, c.y + Math.sin(ang * 1.3) * rr * 1.4, Math.sin(ang) * rr * .6); }
      m.rotation.set(t * .8 + i, t * .6, 0);
      m.scale.setScalar(Math.max(.05, 1 - mash));
    });
    soupMat.opacity = si === 0 ? 0 : Math.min(.55, mash * .7);
    soup.scale.set(1.05 + .08 * Math.sin(t * 2.5), .7 + .05 * Math.sin(t * 3.1), .7);

    // acid bubbles stream off the wall (hook + step 3)
    const ac = si === 0 ? .7 : si === 3 ? 1 : si === 6 ? .4 : .15;
    acid.forEach(({ m, u, a, o: oo }) => { const ph = (t * .5 + oo) % 1; onWall(u, a, lerp(.95, .55, ph), m.position); m.material.opacity = ac * (1 - ph) * (si === 0 ? xr * .5 + .5 : 1); });
    // pepsin chews through
    pep.forEach(({ m, o: oo, a }) => { const vis = focus(3) * ease((lt - 1.2) / .8); m.visible = vis > .02; const ang = a + t * .9; m.position.set(-.45 + Math.cos(ang) * (.5 + oo), -.25 + Math.sin(ang * 1.2) * .6, Math.sin(ang) * .4); m.rotation.set(t * 3 + a, t * 2, 0); m.scale.setScalar(vis); });

    // mucus shield + lining renewal
    mucMat.opacity = si === 4 ? .45 : si >= 5 ? .2 : si === 0 ? 0 : .12;
    mucMat.emissiveIntensity = focus(4) * (.5 + .25 * Math.sin(t * 3));
    sparks.forEach(({ m, u, a }, i) => { onWall(u, a, .97, m.position); const tw = Math.max(0, Math.sin(t * 4 + i * 1.7)); m.rotation.set(t, t * 1.3, 0); m.scale.setScalar(.5 + tw); });
    sparkMat.opacity = focus(4) * ease((lt - 2.2) / .6) * .9;

    // release through the pylorus into the intestine
    drops.forEach(({ m, o: oo }) => { const ph = (t * .35 + oo) % 1; const u = lerp(.6, .92, ph); path.getPointAt(u, P); m.position.copy(P); m.material.opacity = (si === 5 ? 1 : si === 6 ? .5 : 0) * Math.min(1, ph * 6, (1 - ph) * 6) * (u > U_PYL - .01 ? 1 : .6); });
  }
  return { update };
}
