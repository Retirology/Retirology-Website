/**
 * Regenerate the website's brand assets from the 2027 logo masters in this
 * folder (copied from Retirology_App frontend/resources/brand/). The site has
 * no npm, so run it with the desktop app's Electron:
 *
 *   cd ../Retirology_App_2027/frontend
 *   npx electron ../../Retirology_Website/_build/brand/make-assets.cjs
 *
 * Writes assets/logo.png (256), assets/logolarge.png (1024), the favicon set
 * in assets/favicon/ (svg, ico, 96 px, Apple touch, manifest 192/512 —
 * full-bleed so iOS/Android masks don't clip the mark) and assets/og-image.png
 * (1200×630 social preview, Geom from assets/fonts/geom/).
 */
const { app, BrowserWindow } = require("electron");
const fs = require("fs");
const os = require("os");
const path = require("path");

const SITE = path.resolve(__dirname, "..", "..");
const BRAND = __dirname;
const read = (n) => fs.readFileSync(path.join(BRAND, n), "utf8");

// The letter, as in the app masters (bell-curve R, teal→blue with a white
// fade from the crest).
const R = "M41 77V26H60a17 17 0 0 1 0 34M22 94C34 94 41 86 41 77C41 66 48 60 60 60C72 60 79 66 79 77C79 86 86 94 98 94";
const DEFS =
  '<radialGradient id="glow" cx=".5" cy=".74" r=".62"><stop offset="0" stop-color="#2bd4b4" stop-opacity=".34"/><stop offset="1" stop-color="#2bd4b4" stop-opacity="0"/></radialGradient>' +
  '<linearGradient id="hue" x1="17" y1="0" x2="103" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#2bd4b4"/><stop offset="1" stop-color="#3d8bff"/></linearGradient>' +
  '<linearGradient id="fade" x1="0" y1="61" x2="0" y2="91" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>';
const letter = (w) =>
  `<g fill="none" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"><path d="${R}" stroke="url(#hue)"/><path d="${R}" stroke="url(#fade)"/></g>`;
/** Full-bleed square (no rounded corners) with the letter scaled in — for
 * icons the OS masks itself (Apple touch, maskable manifest icons). */
const fullBleed = (scale) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><defs>${DEFS}</defs><rect width="120" height="120" fill="#0b0b0d"/><rect width="120" height="120" fill="url(#glow)"/><g transform="translate(60 60) scale(${scale}) translate(-60 -60)">${letter(10)}</g></svg>`;

async function render(win, svgText, size) {
  const b64 = Buffer.from(svgText).toString("base64");
  const url = await win.webContents.executeJavaScript(`new Promise((ok, fail) => {
    const img = new Image();
    img.onload = () => { const c = document.createElement("canvas"); c.width = ${size}; c.height = ${size};
      const x = c.getContext("2d"); x.imageSmoothingQuality = "high"; x.drawImage(img, 0, 0, ${size}, ${size}); ok(c.toDataURL("image/png")); };
    img.onerror = () => fail(new Error("svg failed"));
    img.src = "data:image/svg+xml;base64,${b64}";
  })`);
  return Buffer.from(url.split(",")[1], "base64");
}

function ico(pngs) {
  const head = Buffer.alloc(6 + 16 * pngs.length);
  head.writeUInt16LE(0, 0); head.writeUInt16LE(1, 2); head.writeUInt16LE(pngs.length, 4);
  let offset = head.length;
  pngs.forEach(({ size, data }, i) => {
    const e = 6 + 16 * i;
    head.writeUInt8(size >= 256 ? 0 : size, e); head.writeUInt8(size >= 256 ? 0 : size, e + 1);
    head.writeUInt16LE(1, e + 4); head.writeUInt16LE(32, e + 6);
    head.writeUInt32LE(data.length, e + 8); head.writeUInt32LE(offset, e + 12);
    offset += data.length;
  });
  return Buffer.concat([head, ...pngs.map((p) => p.data)]);
}

function ogHtml() {
  const font = path.join(SITE, "assets", "fonts", "geom", "Geom-VariableFont_wght.ttf");
  const tile = read("mark-tile.svg").replace(/<!--[\s\S]*?-->\s*/, "");
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Geom;src:url("file://${font}") format("truetype");font-weight:100 900}
html,body{margin:0;width:1200px;height:630px;overflow:hidden}
body{background:radial-gradient(70% 90% at 30% 110%, rgba(43,212,180,.30), transparent 60%),radial-gradient(60% 80% at 95% 0%, rgba(61,139,255,.22), transparent 60%),#000;
  color:#fff;font-family:Geom,system-ui,sans-serif;display:flex;flex-direction:column;justify-content:center;padding:0 96px;box-sizing:border-box}
.row{display:flex;align-items:center;gap:36px}
.row svg{width:176px;height:176px;flex:none}
h1{margin:0;font-size:104px;font-weight:500;letter-spacing:-0.03em;line-height:1}
p{margin:44px 0 0;font-size:38px;font-weight:400;line-height:1.3;color:#d4d4d8;max-width:960px}
.small{margin-top:22px;font-size:27px;color:#a1a1aa}
</style></head><body>
<div class="row">${tile}<h1>Retirology</h1></div>
<p>FIRE planning without the subscription.</p>
<p class="small">Roth ladders · ACA subsidies · Monte Carlo · every state's taxes — buy once, runs on your computer.</p>
</body></html>`;
}

app.whenReady().then(async () => {
  try {
    const win = new BrowserWindow({ show: false, width: 64, height: 64, webPreferences: { offscreen: true } });
    await win.loadURL("about:blank");
    const tile = read("mark-tile.svg"), small = read("mark-tile-small.svg"), tiny = read("mark-tile-16.svg");
    const out = (rel, data) => fs.writeFileSync(path.join(SITE, rel), data);

    out("assets/logo.png", await render(win, tile, 256));
    out("assets/logolarge.png", await render(win, tile, 1024));
    out("assets/favicon/favicon.svg", tile.replace(/<!--[\s\S]*?-->\s*/, ""));
    out("assets/favicon/favicon-96x96.png", await render(win, tile, 96));
    out("assets/favicon/favicon.ico", ico([
      { size: 16, data: await render(win, tiny, 16) },
      { size: 32, data: await render(win, small, 32) },
      { size: 48, data: await render(win, tile, 48) },
    ]));
    out("assets/favicon/apple-touch-icon.png", await render(win, fullBleed(0.82), 180));
    out("assets/favicon/web-app-manifest-192x192.png", await render(win, fullBleed(0.7), 192));
    out("assets/favicon/web-app-manifest-512x512.png", await render(win, fullBleed(0.7), 512));

    // Social preview: an HTML page captured at 1200×630 so Geom renders.
    const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "retirology-og-")), "og.html");
    fs.writeFileSync(tmp, ogHtml());
    const og = new BrowserWindow({ show: false, width: 1200, height: 630, useContentSize: true, webPreferences: { offscreen: true } });
    og.webContents.setZoomFactor(1);
    await og.loadFile(tmp);
    await new Promise((r) => setTimeout(r, 400));
    const shot = await og.webContents.capturePage({ x: 0, y: 0, width: 1200, height: 630 });
    out("assets/og-image.png", shot.resize({ width: 1200, height: 630, quality: "best" }).toPNG());
    console.log("brand assets written");
  } catch (e) {
    console.error(e);
    process.exitCode = 1;
  }
  app.quit();
});
