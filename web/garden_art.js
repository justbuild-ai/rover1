// ROVER1 garden scenery, painted in code (no image files): an illustrated backyard in morning light.
// gardenArt() returns { name: dataURL } for horizon, ground, obstacle1..6 and rover-straight/left/right.
// The sun is on the LEFT in every piece, so light and shadows agree.
(function () {
  let cache = null;
  // small deterministic random generator, so the garden looks the same on every load
  function rng(seed) { return () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }
  function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; }
  const TAU = Math.PI * 2;

  // ---------- horizon: 360° panorama, seamless left/right ----------
  function horizon() {
    const W = 2400, H = 300, HZ = Math.round(H * 0.47), R = rng(7);
    const [c, g] = canvas(W, H);
    const sky = g.createLinearGradient(0, 0, 0, HZ);
    sky.addColorStop(0, "#5b93cf"); sky.addColorStop(0.7, "#a9cdee"); sky.addColorStop(1, "#e3f0f8");
    g.fillStyle = sky; g.fillRect(0, 0, W, HZ + 2);
    const wrap = (x, fn) => { for (const dx of [-W, 0, W]) fn(x + dx); };   // draw near the seam twice
    // sun with a soft glow
    wrap(330, x => { const sg = g.createRadialGradient(x, 48, 4, x, 48, 70);
      sg.addColorStop(0, "rgba(255,250,220,1)"); sg.addColorStop(0.18, "rgba(255,244,200,.9)"); sg.addColorStop(1, "rgba(255,244,200,0)");
      g.fillStyle = sg; g.beginPath(); g.arc(x, 48, 70, 0, TAU); g.fill(); });
    // clouds: clusters of soft white puffs
    for (let i = 0; i < 9; i++) {
      const cx = R() * W, cy = 22 + R() * 60, n = 4 + (R() * 4 | 0);
      for (let k = 0; k < n; k++) {
        const px = cx + (k - n / 2) * 18 + R() * 10, py = cy + R() * 8 - (k % 2) * 8, r = 12 + R() * 14;
        wrap(px, x => { g.fillStyle = "rgba(255,255,255,.85)"; g.beginPath(); g.ellipse(x, py, r * 1.4, r, 0, 0, TAU); g.fill();
          g.fillStyle = "rgba(170,195,220,.35)"; g.beginPath(); g.ellipse(x + 4, py + r * 0.45, r * 1.2, r * 0.45, 0, 0, TAU); g.fill(); });
      }
    }
    // distant hills: sums of whole-cycle sines, so they wrap seamlessly
    const ridge = (base, amp, k1, k2, ph) => x => base - amp * (0.6 * Math.sin(TAU * k1 * x / W + ph) + 0.4 * Math.sin(TAU * k2 * x / W + ph * 2));
    for (const [col, f] of [["#9cc0a8", ridge(HZ - 26, 16, 3, 7, 1)], ["#7fae84", ridge(HZ - 14, 10, 5, 11, 2)]]) {
      g.fillStyle = col; g.beginPath(); g.moveTo(0, HZ + 2);
      for (let x = 0; x <= W; x += 8) g.lineTo(x, f(x));
      g.lineTo(W, HZ + 2); g.closePath(); g.fill();
    }
    // tree line: round canopies, lit from the left
    for (let i = 0; i < 46; i++) {
      const x0 = (i / 46) * W + R() * 30, r = 16 + R() * 20, y = HZ - 6 - r * 0.6;
      wrap(x0, x => {
        g.fillStyle = "#4a3526"; g.fillRect(x - 2, y + r * 0.5, 4, r * 0.7);
        g.fillStyle = "#3f7a3c"; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
        g.fillStyle = "#5a9a4a"; g.beginPath(); g.arc(x - r * 0.3, y - r * 0.25, r * 0.65, 0, TAU); g.fill();
        g.fillStyle = "rgba(20,50,25,.35)"; g.beginPath(); g.arc(x + r * 0.35, y + r * 0.2, r * 0.6, 0, TAU); g.fill();
      });
    }
    // wooden fence along the horizon
    g.fillStyle = "#c79a66"; g.fillRect(0, HZ - 16, W, 3); g.fillRect(0, HZ - 8, W, 3);
    for (let x = 0; x < W; x += 14) { g.fillStyle = "#b6895a"; g.fillRect(x, HZ - 20, 9, 22); g.fillStyle = "#d9b07f"; g.fillRect(x, HZ - 20, 2, 22); }
    // flower bed in front of the fence
    g.fillStyle = "#5b3f2c"; g.fillRect(0, HZ - 1, W, 6);
    const petals = ["#e8455a", "#f4b532", "#f7f2ea", "#b05cc9", "#ff7f50"];
    for (let i = 0; i < 520; i++) {
      const x = R() * W, y = HZ - 4 + R() * 6;
      wrap(x, xx => { g.fillStyle = "#3e7d36"; g.fillRect(xx, y - 5, 1.5, 6);
        g.fillStyle = petals[i % petals.length]; g.beginPath(); g.arc(xx, y - 6, 1.8 + R() * 1.4, 0, TAU); g.fill(); });
    }
    // near lawn (fades into the ground texture on the page)
    const lawn = g.createLinearGradient(0, HZ + 4, 0, H);
    lawn.addColorStop(0, "#6f9f45"); lawn.addColorStop(1, "#5f9140");
    g.fillStyle = lawn; g.fillRect(0, HZ + 4, W, H - HZ - 4);
    for (let i = 0; i < 3000; i++) { const x = R() * W, y = HZ + 6 + R() * (H - HZ - 6);
      g.strokeStyle = R() < 0.5 ? "rgba(140,190,90,.5)" : "rgba(40,90,35,.4)"; g.lineWidth = 1;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + R() * 2 - 1, y - 2 - (y - HZ) * 0.04); g.stroke(); }
    return c.toDataURL("image/jpeg", 0.85);
  }

  // ---------- ground: seamless lawn tile seen from above ----------
  function ground() {
    const S = 512, R = rng(11), [c, g] = canvas(S, S);
    g.fillStyle = "#679a3f"; g.fillRect(0, 0, S, S);
    const tile = (x, y, fn) => { for (const dx of [-S, 0, S]) for (const dy of [-S, 0, S]) fn(x + dx, y + dy); };
    for (let i = 0; i < 70; i++) {     // soft mowing patches
      const x = R() * S, y = R() * S, r = 30 + R() * 60, light = R() < 0.5;
      tile(x, y, (xx, yy) => { const rg = g.createRadialGradient(xx, yy, 0, xx, yy, r);
        rg.addColorStop(0, light ? "rgba(150,195,95,.25)" : "rgba(40,80,30,.22)"); rg.addColorStop(1, "rgba(0,0,0,0)");
        g.fillStyle = rg; g.beginPath(); g.arc(xx, yy, r, 0, TAU); g.fill(); });
    }
    for (let i = 0; i < 9000; i++) {   // grass blades, lit from the left
      const x = R() * S, y = R() * S, len = 3 + R() * 5, a = -Math.PI / 2 + (R() - 0.5) * 0.9;
      const col = R() < 0.55 ? `rgba(${120 + R() * 50 | 0},${170 + R() * 40 | 0},${70 + R() * 30 | 0},.7)` : `rgba(${35 + R() * 25 | 0},${85 + R() * 30 | 0},${30 + R() * 20 | 0},.6)`;
      tile(x, y, (xx, yy) => { if (xx < -8 || yy < -8 || xx > S + 8 || yy > S + 8) return;
        g.strokeStyle = col; g.lineWidth = 1.2; g.beginPath(); g.moveTo(xx, yy); g.lineTo(xx + Math.cos(a) * len, yy + Math.sin(a) * len); g.stroke(); });
    }
    for (let i = 0; i < 18; i++) {     // clover and daisies
      const x = R() * S, y = R() * S, daisy = R() < 0.5;
      tile(x, y, (xx, yy) => {
        if (daisy) { g.fillStyle = "#fbfaf4"; for (let k = 0; k < 8; k++) { const t = k * TAU / 8; g.beginPath(); g.ellipse(xx + Math.cos(t) * 3, yy + Math.sin(t) * 3, 2.2, 1, t, 0, TAU); g.fill(); }
          g.fillStyle = "#f2c230"; g.beginPath(); g.arc(xx, yy, 1.8, 0, TAU); g.fill(); }
        else { g.fillStyle = "#4f8e3a"; for (let k = 0; k < 3; k++) { const t = k * TAU / 3; g.beginPath(); g.arc(xx + Math.cos(t) * 2.6, yy + Math.sin(t) * 2.6, 2.6, 0, TAU); g.fill(); } }
      });
    }
    return c.toDataURL("image/jpeg", 0.85);
  }

  // ---------- obstacles: transparent sprites, light from the left ----------
  function sprite(w, h, draw) {   // draw, then trim the empty border so the page sizes the object, not the canvas
    const [c, g] = canvas(w, h); draw(g, w, h);
    const d = g.getImageData(0, 0, w, h).data; let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (d[(y * w + x) * 4 + 3] > 16) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (x1 < 0) return c.toDataURL("image/png");
    const [t, tg] = canvas(x1 - x0 + 1, y1 - y0 + 1); tg.drawImage(c, -x0, -y0); return t.toDataURL("image/png");
  }
  const shade = (g, x0, x1, light, dark) => { const lg = g.createLinearGradient(x0, 0, x1, 0); lg.addColorStop(0, light); lg.addColorStop(1, dark); return lg; };

  const obstacles = {
    obstacle1: () => sprite(200, 220, (g) => {      // terracotta pot with geraniums
      g.fillStyle = "#3d7a33"; for (let i = 0; i < 14; i++) { const a = -Math.PI * (0.1 + 0.8 * i / 13); g.beginPath(); g.ellipse(100 + Math.cos(a) * 52, 92 + Math.sin(a) * 40, 20, 13, a, 0, TAU); g.fill(); }
      for (const [x, y] of [[70, 50], [102, 36], [134, 52], [88, 70], [120, 72]]) { g.fillStyle = "#e23d4f"; for (let k = 0; k < 6; k++) { const t = k * TAU / 6; g.beginPath(); g.arc(x + Math.cos(t) * 7, y + Math.sin(t) * 7, 6, 0, TAU); g.fill(); } g.fillStyle = "#ff8a8f"; g.beginPath(); g.arc(x - 3, y - 3, 4, 0, TAU); g.fill(); }
      g.fillStyle = shade(g, 40, 160, "#e0885a", "#9c4f2c"); g.beginPath(); g.moveTo(48, 112); g.lineTo(152, 112); g.lineTo(138, 212); g.lineTo(62, 212); g.closePath(); g.fill();
      g.fillStyle = shade(g, 36, 164, "#eb9a6c", "#a8583a"); g.fillRect(40, 100, 120, 20);
    }),
    obstacle2: () => sprite(240, 180, (g) => {      // galvanized watering can
      g.strokeStyle = "#8d969c"; g.lineWidth = 9; g.beginPath(); g.arc(112, 58, 40, Math.PI * 1.05, Math.PI * 1.95); g.stroke();
      g.strokeStyle = "#9aa3a9"; g.lineWidth = 7; g.beginPath(); g.moveTo(160, 120); g.lineTo(222, 54); g.stroke();
      g.fillStyle = "#b9c1c6"; g.beginPath(); g.ellipse(224, 52, 9, 6, -0.8, 0, TAU); g.fill();
      g.fillStyle = shade(g, 50, 175, "#dfe5e8", "#7f888e"); g.fillRect(55, 70, 115, 100); g.beginPath(); g.ellipse(112, 70, 58, 12, 0, 0, TAU); g.fill();
      g.fillStyle = "rgba(255,255,255,.35)"; g.fillRect(66, 78, 10, 84);
      g.fillStyle = "rgba(0,0,0,.15)"; g.fillRect(55, 110, 115, 4); g.fillRect(55, 140, 115, 4);
    }),
    obstacle3: () => sprite(220, 150, (g) => {      // smooth garden stone
      const rg = g.createRadialGradient(80, 60, 10, 110, 90, 110); rg.addColorStop(0, "#c9c7c1"); rg.addColorStop(0.6, "#8f8d88"); rg.addColorStop(1, "#5d5b57");
      g.fillStyle = rg; g.beginPath(); g.moveTo(20, 140); g.bezierCurveTo(10, 70, 70, 18, 120, 22); g.bezierCurveTo(180, 26, 214, 90, 200, 140); g.closePath(); g.fill();
      g.fillStyle = "rgba(255,255,255,.25)"; g.beginPath(); g.ellipse(85, 55, 28, 12, -0.4, 0, TAU); g.fill();
    }),
    obstacle4: () => sprite(200, 190, (g) => {      // tree stump
      g.fillStyle = shade(g, 30, 170, "#9b7048", "#4f3520"); g.beginPath(); g.moveTo(34, 60); g.lineTo(166, 60); g.lineTo(176, 182); g.lineTo(24, 182); g.closePath(); g.fill();
      g.strokeStyle = "rgba(40,25,12,.5)"; g.lineWidth = 3; for (const x of [55, 85, 115, 145]) { g.beginPath(); g.moveTo(x, 66); g.lineTo(x + 4, 180); g.stroke(); }
      g.fillStyle = "#d8b07a"; g.beginPath(); g.ellipse(100, 60, 66, 22, 0, 0, TAU); g.fill();
      g.strokeStyle = "#b48a57"; g.lineWidth = 2; for (const r of [14, 28, 44, 58]) { g.beginPath(); g.ellipse(100, 60, r, r / 3, 0, 0, TAU); g.stroke(); }
      g.fillStyle = "#4a8a36"; g.beginPath(); g.ellipse(52, 176, 30, 9, 0, 0, TAU); g.fill();
    }),
    obstacle5: () => sprite(220, 200, (g) => {      // garden hose on a reel
      g.fillStyle = "#3b3f44"; g.fillRect(28, 150, 164, 12); g.fillRect(40, 60, 10, 100); g.fillRect(170, 60, 10, 100);
      for (let k = 0; k < 7; k++) { g.strokeStyle = k % 2 ? "#2f8f3e" : "#3fae4f"; g.lineWidth = 10; g.beginPath(); g.ellipse(110, 100, 66 - k * 7, 66 - k * 7, 0, 0, TAU); g.stroke(); }
      g.fillStyle = "#e0a42b"; g.beginPath(); g.arc(110, 100, 14, 0, TAU); g.fill();
      g.fillStyle = "rgba(255,255,255,.18)"; g.beginPath(); g.arc(88, 74, 30, Math.PI, Math.PI * 1.6); g.lineTo(110, 100); g.fill();
    }),
    obstacle6: () => sprite(240, 170, (g) => {      // wooden planter with herbs
      for (let i = 0; i < 26; i++) { const x = 40 + i * 6.4, h = 40 + (i * 37 % 30); g.strokeStyle = i % 3 ? "#4f9a3e" : "#6cb84f"; g.lineWidth = 4; g.beginPath(); g.moveTo(x, 80); g.quadraticCurveTo(x - 6, 80 - h / 2, x + (i % 2 ? 6 : -6), 80 - h); g.stroke(); }
      g.fillStyle = shade(g, 20, 220, "#c9955f", "#7a5232"); g.fillRect(20, 76, 200, 86);
      g.fillStyle = "rgba(60,35,15,.35)"; for (const y of [104, 132]) g.fillRect(20, y, 200, 3);
      g.fillStyle = "#d9aa75"; g.fillRect(16, 70, 208, 10);
    }),
  };

  // ---------- rover: the real car seen from behind (sensor at the far end) ----------
  function rover(turn) {   // turn: 0 straight, 1 turned left (right view is a mirror)
    const W = 480, H = 380;
    return sprite(W, H, (g) => {
      g.translate(W / 2, H / 2 + 20);
      if (turn) g.transform(1, 0, -0.22, 1, 0, 0), g.scale(0.94, 1), g.translate(-18, 0);
      const wheel = (x, y, w, h) => { g.fillStyle = "#151515"; g.fillRect(x, y, w, h); g.fillStyle = "#2c2c2c"; for (let t = y + 4; t < y + h - 2; t += 9) g.fillRect(x + 2, t, w - 4, 3);
        g.fillStyle = "rgba(255,255,255,.12)"; g.fillRect(x, y, 4, h); };
      wheel(-178, -40, 44, 100); wheel(134, -40, 44, 100);          // front wheels (further away)
      g.fillStyle = "#f2c316"; g.fillRect(-138, 0, 40, 34); g.fillRect(98, 0, 40, 34);   // yellow gear motors
      g.fillStyle = "#1c1c1e"; g.fillRect(-150, -12, 300, 34);      // lower acrylic deck
      g.fillStyle = "#2a2a2d"; g.fillRect(-150, -12, 300, 5);
      g.fillStyle = "#c9a227"; for (const x of [-120, 112]) g.fillRect(x, -60, 8, 56);   // brass standoffs
      g.fillStyle = "#232326"; g.fillRect(-160, -74, 320, 22);       // upper deck
      g.fillStyle = "#38383c"; g.fillRect(-160, -74, 320, 5);
      g.fillStyle = shade(g, -120, 120, "#2f6fd6", "#173d86"); g.fillRect(-115, -122, 230, 50);   // blue board
      g.fillStyle = "#e9e9e9"; for (let x = -90; x < 90; x += 12) g.fillRect(x, -110, 6, 5);
      g.strokeStyle = "#e5483c"; g.lineWidth = 3; g.beginPath(); g.moveTo(-60, -90); g.bezierCurveTo(-80, -40, -40, -30, -20, -8); g.stroke();
      g.strokeStyle = "#f4f4f4"; g.beginPath(); g.moveTo(40, -88); g.bezierCurveTo(70, -50, 40, -30, 20, -8); g.stroke();
      g.fillStyle = "#3a3a3d"; g.fillRect(-36, -150, 72, 36);        // sensor (seen from the back)
      g.fillStyle = "#1d58b8"; g.fillRect(-32, -146, 64, 28);
      g.fillStyle = "#c8ccd0"; g.beginPath(); g.arc(-15, -150, 10, Math.PI, 0); g.arc(15, -150, 10, Math.PI, 0); g.fill();
      g.fillStyle = "#262628"; g.fillRect(-90, -50, 180, 38);        // battery pack
      g.fillStyle = "#c33"; g.fillRect(-90, -50, 180, 4);
      g.fillStyle = "#3b3b3e"; g.fillRect(-56, -32, 4, 20);
      wheel(-212, 0, 68, 128); wheel(144, 0, 68, 128);               // rear wheels (nearest the camera)
      g.fillStyle = "#e23d3d"; g.fillRect(-10, -2, 20, 6);           // red power light
    });
  }
  function mirror(url) {   // right turn = mirrored left turn
    return new Promise(res => { const i = new Image(); i.onload = () => { const [c, g] = canvas(i.width, i.height);
      g.translate(i.width, 0); g.scale(-1, 1); g.drawImage(i, 0, 0); res(c.toDataURL("image/png")); }; i.src = url; });
  }

  window.gardenArt = async function () {
    if (cache) return cache;
    const out = { horizon: horizon(), ground: ground(), "rover-straight": rover(0), "rover-left": rover(1) };
    for (const [k, f] of Object.entries(obstacles)) out[k] = f();
    out["rover-right"] = await mirror(out["rover-left"]);
    return (cache = out);
  };
})();
