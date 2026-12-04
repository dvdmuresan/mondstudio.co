/**
 * Listening shelf: a modular chrome-tube shelf, two bays wide, with ball joints
 * at every node. On top: books, the turntable in the
 * middle, a lamp. Under it a layer of two locking drawers; below that, open, a
 * run of record sleeves, two speakers and the sampler between them. The object
 * under the pointer lifts off its board and takes the bright edge; the rest
 * stay put. At rest the platter is the one bright mark. The slider is the lift.
 *
 * The left drawer opens on click and a jack-in-the-box springs out of it.
 *
 * World: s runs along the shelf, t is its depth (front at t = D). Hit test:
 * each object's resting screen box (rule 01).
 */
const {
  Cam, circ, facing, fit, hull, open, poly, prism, proj, rad, ringAt, rings, rrect, run, seg,
  tset, tval, tdone, tween, disposer, mk, solid, put, place, pointer, register, spring, stepS,
} = HL;

const L = 180, D = 50, FT = 3, Z0 = 7, ZD = 46, Z1 = 68;
const SP = [14, 140], VB = 52, BK = [[10, 5, 27], [15.6, 6, 30], [22.2, 4.5, 25]];
const LOW = 11, NV = 9, VT = 0.8, VS = 28;

const off = (ring, cx, cy) => ring.map((q) => ({ ...q, u: q.u + cx, v: q.v + cy }));

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let lift = value;

  const C = Cam(55, 0.38, 1.42);
  const Pw = (s, t, z) => [t, s, z];
  fit(C, [Pw(-4, -4, 0), Pw(L + 4, D + 4, 0), Pw(L + 4, -4, 0), Pw(-4, D + 4, 0), Pw(162, 26, Z1 + 34 + 16), Pw(0, 0, Z1 + 3)], 200, 166);
  const P0 = proj(C), front = facing(C), Q = (s, t, z) => P0(t, s, z);
  const box = (s0, t0, s1, t1, z0, z1, r, b) => { const [o, i] = rings(t0, s0, t1, s1, r, b); return prism(P0, front, o, i, z0, z1); };
  const cyl = (s, t, R, z0, z1, b) => prism(P0, front, off(circ(R, 16), t, s), off(circ(R - b, 16), t, s), z0, z1);
  const ring = (s, t, R, z) => poly(off(circ(R, 16), s, t).map((q) => Q(q.u, q.v, z)));
  const sleeve = rrect(11, 0, 39, VS, 1.5, 3);

  const OBJS = {
    vinyl: { tier: Z0, boxes: [[VB, 11, VB + 38, 39, Z0, Z0 + 32]], make(g) {
      const sl = [];
      for (let i = 0; i < NV; i++) {
        const bk = mk("path", { class: "lo" }, g), dc = i === NV - 1 ? mk("path", { class: "sil" }, g) : null;
        sl.push({ bk, dc, fc: mk("path", { class: "sil" }, g) });
      }
      const last = sl[NV - 1];
      return { hi: [last.fc, last.dc], draw(z, dy) {
        sl.forEach((e, i) => {
          // each sleeve leans onto the next; the front one stands nearly upright, its record peeking out
          const sb = VB + i * 3.4, th = rad(22 - i * 2), s = Math.sin(th), c = Math.cos(th);
          const w = (u, v, k) => Q(sb + v * s + k, u + dy, z + v * c);
          e.bk.setAttribute("d", poly(sleeve.map((q) => w(q.u, q.v, 0))));
          e.fc.setAttribute("d", poly(sleeve.map((q) => w(q.u, q.v, VT))));
          if (e.dc) e.dc.setAttribute("d", poly(off(circ(13, 16), 25, 18.5).map((q) => w(q.u, q.v, VT / 2))));
        });
      } };
    } },
    speakers: { tier: Z0, boxes: SP.map((s) => [s, 12, s + 22, 36, Z0, Z0 + 30]), make(g, g2) {
      // two groups: the far speaker paints before the records, the near one after the sampler
      const sp = [g, g2].map((h) => [solid(h), mk("path", { class: "nf" }, h), mk("path", { class: "nf lo" }, h)]);
      return { hi: sp.map((e) => e[0].sil), draw(z, dy) {
        sp.forEach(([b, dr, dl], k) => {
          const s = SP[k], onF = (R, h) => poly(off(circ(R, 16), s + 11, h).map((q) => Q(q.u, 36 + dy, z + q.v)));
          put(b, box(s, 12 + dy, s + 22, 36 + dy, z, z + 30, 2.5, 1));
          dr.setAttribute("d", onF(7.5, 10) + onF(3, 23));   // woofer and tweeter
          dl.setAttribute("d", onF(3.5, 10) + onF(1.2, 23)); // their dust caps
        });
      } };
    } },
    mpc: { tier: Z0, boxes: [[94, 8, 130, 44, Z0, Z0 + 4]], make(g) {
      const b = solid(g), pads = mk("path", { class: "nf lo" }, g), ui = mk("path", { class: "nf" }, g);
      return { hi: [b.sil], draw(z, dy) {
        put(b, box(94, 8 + dy, 130, 44 + dy, z, z + 4, 2.5, 1));
        let d = "";
        for (let k = 0; k < 16; k++) {
          const c = k % 4, r = Math.floor(k / 4);
          d += poly(rrect(96 + c * 5, 21 + r * 5 + dy, 100 + c * 5, 25 + r * 5 + dy, 0.8, 2).map((q) => Q(q.u, q.v, z + 4)));
        }
        pads.setAttribute("d", d);
        ui.setAttribute("d", poly(rrect(117, 10 + dy, 127, 18 + dy, 1, 2).map((q) => Q(q.u, q.v, z + 4)))
          + [25, 31, 37].map((v) => ring(123.5, v + dy, 1.3, z + 4) + ring(119, v + dy, 1.3, z + 4)).join(""));
      } };
    } },
    books: { tier: Z1, boxes: [[10, 12, 48, 40, Z1, Z1 + 30]], make(g) {
      const up = BK.map(() => solid(g)), fl = solid(g), bands = mk("path", { class: "nf lo" }, g);
      return { hi: [...up.map((x) => x.sil), fl.sil], draw(z) {
        let d = "";
        BK.forEach(([s, w, h], i) => {
          put(up[i], box(s, 14, s + w, 38, z, z + h, 1, 0.5));
          d += seg(Q(s + 0.6, 38, z + h - 4), Q(s + w - 0.6, 38, z + h - 4)) + seg(Q(s + 0.6, 38, z + 4), Q(s + w - 0.6, 38, z + 4));
        });
        put(fl, box(30, 12, 48, 40, z, z + 4, 1.2, 0.6)); // one lying flat
        bands.setAttribute("d", d);
      } };
    } },
    turntable: { tier: Z1, boxes: [[62, 6, 116, 44, Z1, Z1 + 10]], make(g) {
      const pl = solid(g), pv = solid(g), pt = solid(g), m = mk("path", { class: "nf lo" }, g), arm = mk("path", { class: "nf" }, g);
      return { hi: [pl.sil, pt.sil], rest: pt.sil, draw(z) {
        put(pl, box(62, 6, 116, 44, z, z + 5, 3, 1.2));
        put(pv, cyl(68, 11, 2.6, z + 5, z + 10, 0.9));
        put(pt, cyl(91, 25, 15, z + 5, z + 7, 1));
        m.setAttribute("d", ring(91, 25, 10, z + 7) + ring(91, 25, 3.5, z + 7)); // grooves, label
        arm.setAttribute("d", open([Q(68, 11, z + 10), Q(71, 27, z + 9), Q(79, 32, z + 8)]) + seg(Q(77, 30, z + 8), Q(81, 34.5, z + 8)));
      } };
    } },
    lamp: { tier: Z1, boxes: [[150, 14, 174, 38, Z1, Z1 + 34]], make(g) {
      const base = solid(g), stem = solid(g), sh = solid(g);
      const foot = off(circ(12, 16), 26, 162), top = off(circ(6.5, 16), 26, 162), inn = off(circ(5.5, 16), 26, 162);
      return { hi: [base.sil, sh.sil], draw(z) {
        put(base, cyl(162, 26, 6, z, z + 3, 1));
        put(stem, cyl(162, 26, 1, z + 3, z + 19, 0.3));
        put(sh, { sil: poly(hull(ringAt(P0, foot, z + 18).concat(ringAt(P0, top, z + 34)))), crease: open(ringAt(P0, run(inn, front), z + 34)) });
      } };
    } },
  };

  // the frame: tubes along s, tubes along t, posts, ball joints
  const g = mk("g", {}, svg), TR = 1.1;
  const barS = (t, z) => put(solid(g), box(0, t - TR, L, t + TR, z - TR, z + TR, TR, 0.4));
  const barT = (s, z) => put(solid(g), box(s - TR, 0, s + TR, D, z - TR, z + TR, TR, 0.4));
  const post = (s, t) => { put(solid(g), cyl(s, t, 1.6, 0, FT, 0.5)); put(solid(g), cyl(s, t, 1.2, FT, Z1, 0.4)); };
  const balls = (s, t) => [Z0 - 1, ZD, Z1].forEach((z) => place(mk("ellipse", { rx: 2.6, ry: 2.6 }, g), Q(s, t, z)));
  const LEVELS = [Z0 - 1, ZD, Z1];

  // paint, back to front: far frame, bottom panel, lower things, drawer layer, top things, near frame
  post(0, 0); post(90, 0);
  LEVELS.forEach((z) => { barS(0, z); barT(0, z); });
  balls(0, 0); balls(90, 0);
  put(solid(g), box(1.5, 1.5, L - 1.5, D - 1.5, Z0 - 2, Z0, 2, 0.8));
  const objs = [];
  const add = (name, ...gs) => { const o = OBJS[name], m = o.make(...(gs.length ? gs : [mk("g", {}, g)])); objs.push({ name, ...o, ...m, tw: tween(0), last: 0 }); };
  const gSp = mk("g", {}, g);
  add("vinyl"); add("mpc"); add("speakers", gSp, mk("g", {}, g));
  put(solid(g), box(1.5, 1.5, L - 1.5, D - 1.5, ZD, Z1, 2, 1));
  // a lock on each drawer front (the left one travels with its drawer)
  const lockAt = (s, t, parent) => [
    mk("path", { class: "nf", d: poly(circ(2.4, 12).map((q) => Q(s + q.u, t, 61 + q.v))) }, parent),
    mk("path", { class: "nf lo", d: poly(circ(1, 8).map((q) => Q(s + q.u, t, 61 + q.v))) }, parent),
  ];
  lockAt(45, D - 1.5, g); const lockL = lockAt(135, D - 1.5, g); // s runs right to left on screen: 90–180 is the left bay
  // the left drawer's front: its outline lights up on hover, the hole shows once it is out
  const DS0 = 92.5, DS1 = 177.5, DF = D - 1.5, DZ0 = ZD + 1.5, DZ1 = Z1 - 1.5, DC = (DS0 + DS1) / 2, OUT = 36;
  const faceD = (i) => poly([Q(DS0 + i, DF, DZ0 + i), Q(DS1 - i, DF, DZ0 + i), Q(DS1 - i, DF, DZ1 - i), Q(DS0 + i, DF, DZ1 - i)]);
  const dHint = mk("path", { class: "nf hi", d: faceD(0.8), style: "display:none" }, g);
  const dHole = mk("path", { class: "nf", d: faceD(0), style: "display:none" }, g);
  add("books"); add("turntable"); add("lamp");
  [[0, D], [90, D], [L, 0], [L, D]].forEach(([s, t]) => post(s, t));
  LEVELS.forEach((z) => { barS(D, z); barT(L, z); });
  [[0, D], [90, D], [L, 0], [L, D]].forEach(([s, t]) => balls(s, t));

  // ---- the left drawer pulled out, and the jack-in-the-box inside it (painted last: it is nearest) ----
  const gd = mk("g", { style: "display:none" }, g);
  const dBox = solid(gd), dTray = mk("path", { class: "nf" }, gd);
  const gc = mk("g", { style: "display:none" }, gd);
  const cSpring = mk("path", { class: "nf" }, gc), cCollar = mk("path", {}, gc);
  const cHead = mk("ellipse", { class: "sil" }, gc), cFace = mk("path", { class: "nf" }, gc);
  const cEyes = [mk("ellipse", { class: "dot" }, gc), mk("ellipse", { class: "dot" }, gc)], cNose = mk("ellipse", { class: "dot" }, gc);
  const cHat = mk("path", { class: "sil" }, gc), cBand = mk("path", { class: "nf lo" }, gc), cPom = mk("ellipse", { class: "sil" }, gc);
  // the drawer front and its top rim, painted over the spring: it rises from inside the drawer
  const dFront = mk("path", { class: "sil" }, gd), dRim = mk("path", {}, gd);
  const dLock = [mk("path", { class: "nf" }, gd), mk("path", { class: "nf lo" }, gd)];
  const COS_E = Math.sqrt(1 - 0.38 * 0.38);
  const disc = (el, [x, y], r) => { el.setAttribute("cx", x.toFixed(2)); el.setAttribute("cy", y.toFixed(2)); el.setAttribute("rx", r.toFixed(2)); el.setAttribute("ry", r.toFixed(2)); };
  const sDraw = spring(0, { k: 140, c: 24 }), sPop = spring(0, { k: 260, c: 9 });
  let isOpen = false, popAt = 0, dBoxPx = null;

  function drawDrawer(now) {
    const o = Math.max(0, sDraw.x), e = Math.max(0, sPop.x), on = o > 0.003;
    gd.style.display = on ? "" : "none";
    dHole.style.display = on ? "" : "none";
    lockL.forEach((el) => (el.style.display = on ? "none" : ""));
    if (!on) { dBoxPx = null; return; }
    const t1 = DF + OUT * o;
    put(dBox, box(DS0, DF, DS1, t1, DZ0, DZ1, 1.2, 0.6));
    dTray.setAttribute("d", poly([Q(DS0 + 2.5, DF, DZ1), Q(DS1 - 2.5, DF, DZ1), Q(DS1 - 2.5, t1 - 2.5, DZ1), Q(DS0 + 2.5, t1 - 2.5, DZ1)]));
    dLock[0].setAttribute("d", poly(circ(2.4, 12).map((q) => Q(135 + q.u, t1, 56.5 + q.v))));
    dLock[1].setAttribute("d", poly(circ(1, 8).map((q) => Q(135 + q.u, t1, 56.5 + q.v))));
    dFront.setAttribute("d", poly([Q(DS0 + 0.6, t1, DZ0), Q(DS1 - 0.6, t1, DZ0), Q(DS1 - 0.6, t1, DZ1), Q(DS0 + 0.6, t1, DZ1)]));
    dRim.setAttribute("d", poly([Q(DS0 + 2.5, t1 - 2.5, DZ1), Q(DS1 - 2.5, t1 - 2.5, DZ1), Q(DS1 - 0.6, t1, DZ1), Q(DS0 + 0.6, t1, DZ1)]));
    const pts = [Q(DS0, DF, DZ0), Q(DS1, DF, DZ0), Q(DS0, t1, DZ0), Q(DS1, t1, DZ0), Q(DS0, DF, DZ1), Q(DS1, t1, DZ1)];

    const show = e > 0.02;
    gc.style.display = show ? "" : "none";
    if (show) {
      const ct = DF + OUT * o * 0.55, z0 = DZ1, H = 36 * e, zb = DZ0 + 2;
      const age = popAt ? (now - popAt) : 1e9;
      const lean = 4.5 * Math.exp(-age / 420) * Math.sin(age / 60);
      // the spring: a helix that bends with the sway
      const helix = [];
      for (let i = 0; i <= 72; i++) {
        const f = i / 72, a = f * Math.PI * 2 * 9, ls = lean * f * f;
        helix.push(Q(DC + ls + 3.4 * Math.cos(a), ct + 3.4 * Math.sin(a), zb + f * (z0 + H - zb)));
      }
      cSpring.setAttribute("d", open(helix));
      const hs = DC + lean, zc = z0 + H + 0.6, RH = 7.5, zh = zc + RH * 0.8;
      // ruffled collar
      const ruff = [];
      for (let i = 0; i < 20; i++) { const a = i / 20 * Math.PI * 2, r = i % 2 ? 6.8 : 10.5; ruff.push(Q(hs + r * Math.cos(a), ct + r * Math.sin(a), zc)); }
      cCollar.setAttribute("d", poly(ruff));
      // head and face, drawn in screen space
      const c = Q(hs, ct, zh), up = Q(hs, ct, zh + 1), k = Math.hypot(up[0] - c[0], up[1] - c[1]) / COS_E, rs = RH * k;
      disc(cHead, c, rs);
      const F = k * RH / 5.5; // face features are drawn for a 5.5 head and scaled
      disc(cEyes[0], [c[0] - 2 * F, c[1] - 1.1 * F], 0.75 * F);
      disc(cEyes[1], [c[0] + 2 * F, c[1] - 1.1 * F], 0.75 * F);
      disc(cNose, [c[0], c[1] + 0.8 * F], 1.3 * F);
      const smile = [];
      for (let x = -3; x <= 3; x += 0.5) smile.push([c[0] + x * F, c[1] + (2.3 + 1 * (1 - (x / 3) ** 2)) * F]);
      cFace.setAttribute("d", open(smile));
      // pointed hat with a pompom
      const hb = zh + RH * 0.7, brim = off(circ(5.3, 16), ct, hs), tip = Q(hs + lean * 0.6 + 1.6, ct, hb + 15);
      cHat.setAttribute("d", poly(hull(ringAt(P0, brim, hb).concat([tip]))));
      cBand.setAttribute("d", open(ringAt(P0, run(off(circ(3.7, 16), ct, hs + 0.45), front), hb + 4.6)));
      disc(cPom, tip, 1.9 * k);
      pts.push([c[0] - rs, c[1] - rs], [c[0] + rs, c[1] + rs], tip);
    }
    dBoxPx = hull(pts);
  }

  const faceHull = hull([Q(DS0, DF, DZ0), Q(DS1, DF, DZ0), Q(DS0, DF, DZ1), Q(DS1, DF, DZ1)]);
  // point in convex polygon, with a little slack
  const inside = (poly, [x, y]) => {
    let sign = 0;
    for (let i = 0; i < poly.length; i++) {
      const [ax, ay] = poly[i], [bx, by] = poly[(i + 1) % poly.length];
      const cr = (bx - ax) * (y - ay) - (by - ay) * (x - ax);
      if (Math.abs(cr) < 1.5 * Math.hypot(bx - ax, by - ay)) continue;
      const sg = Math.sign(cr);
      if (sign && sg !== sign) return false;
      sign = sg;
    }
    return true;
  };
  const inDrawer = (p) => inside(dBoxPx || faceHull, p);

  let last = performance.now();
  const DB = register(stage, (dt, now) => {
    const step = Math.min(dt || (now - last) / 1000, 0.05); last = now;
    let moving = stepS(sDraw, step);
    // the jack waits for the drawer, and goes back in before the drawer closes
    if (isOpen && sDraw.x > 0.8 && sPop.t !== 1) { sPop.t = 1; popAt = now; }
    if (!isOpen && sPop.x < 0.15 && sDraw.t !== 0) sDraw.t = 0;
    moving = stepS(sPop, step) || moving;
    drawDrawer(now);
    return moving || sPop.t !== (isOpen ? 1 : 0) || sDraw.t !== (isOpen ? 1 : 0) || (popAt && now - popAt < 2500);
  });
  bag.add(DB.unregister);
  function toggleDrawer() {
    isOpen = !isOpen;
    if (isOpen) { sDraw.t = 1; } else { sPop.t = 0; popAt = 0; }
    DB.wake();
  }

  const tt = objs.find((o) => o.rest);
  objs.forEach((o) => o.draw(o.tier, 0));
  tt.rest.classList.add("hi");

  // resting screen boxes: they never move, and nothing draws them
  const sbox = objs.map((o) => o.boxes.map(([s0, t0, s1, t1, z0, z1]) => {
    const pts = [];
    for (const s of [s0, s1]) for (const t of [t0, t1]) for (const z of [z0, z1]) pts.push(Q(s, t, z));
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  }));
  function hit([x, y]) {
    let best = -1, bd = Infinity;
    sbox.forEach((bs, i) => bs.forEach(([a, b, c, d]) => {
      if (x < a - 2 || x > c + 2 || y < b - 2 || y > d + 2) return;
      const dd = Math.hypot(x - (a + c) / 2, y - (b + d) / 2);
      if (dd < bd) { bd = dd; best = i; }
    }));
    return best;
  }

  const B = register(stage, (_dt, now) => {
    let moving = false;
    objs.forEach((o) => {
      const v = tval(o.tw, now);
      // the lower tier has the drawers over it: it rises a little and slides out towards the viewer
      if (v !== o.last) { o.last = v; o.draw(o.tier + (o.tier === Z0 ? Math.min(v, 3) : v), o.tier === Z0 ? v : 0); }
      if (!tdone(o.tw, now)) moving = true;
    });
    return moving;
  });
  bag.add(B.unregister);

  let act = -1;
  function aim() {
    const now = performance.now();
    objs.forEach((o, i) => {
      tset(o.tw, i === act ? (o.tier === Z0 ? Math.min(lift, LOW) : lift) : 0, now, 0); // the lower tier stops short of the front tube
      o.hi.forEach((el) => el.classList.toggle("hi", i === act));
    });
    tt.rest.classList.toggle("hi", act < 0 || objs[act] === tt);
    read.textContent = act < 0 ? "rest" : objs[act].name;
    B.wake();
  }
  const setActive = (a) => { if (a !== act) { act = a; aim(); } };
  let overDrawer = false;
  function setDrawerHover(on) {
    if (on === overDrawer) return;
    overDrawer = on;
    dHint.style.display = on && !isOpen ? "" : "none";
    dBox.sil.classList.toggle("hi", on);
    stage.style.cursor = on ? "pointer" : "";
    read.textContent = on ? (isOpen ? "drawer-open" : "drawer") : (act < 0 ? "rest" : objs[act].name);
  }
  const onMove = (p) => {
    const a = hit(p);
    const d = inDrawer(p); // the drawer front is nearer than anything it overlaps on screen
    setActive(d ? -1 : a);
    setDrawerHover(d);
  };
  bag.add(pointer(stage, {
    move: onMove,
    down: (p, e) => {
      onMove(p);
      // only a real click opens it, never the unseen tour pointer
      if (overDrawer && e && e.isTrusted) { toggleDrawer(); overDrawer = false; setDrawerHover(true); }
    },
    leave: () => { setActive(-1); setDrawerHover(false); },
  }));
  bag.add(() => svg.replaceChildren());

  return { set: (v) => { lift = v; aim(); }, destroy: bag.dispose };
}

hairline({
  name: "listening-shelf",
  means: "A chrome-tube shelf of books, turntable, lamp, records, sampler and speakers: the thing under the pointer lifts off its board.",
  rules: [1, 4, 5, 6, 8],
  range: [4, 10, 16],
  tour: [[199, 113], [174, 204], [233, 157], null],
  mount,
});
