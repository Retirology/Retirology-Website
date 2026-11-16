/**
 * Convert app screenshots (PNG, any size) to the site's screenshots/*.webp
 * at 1600×1035. The site has no npm, so run it with the desktop app's
 * Electron:
 *
 *   cd ../Retirology_App_2027/frontend
 *   npx electron ../../Retirology_Website/_build/shots/to-webp.cjs <png dir>
 *
 * Every <name>.png in the folder becomes screenshots/<name>.webp. WIDTH=2400
 * SUFFIX=-hero makes a larger copy (screenshots/<name>-hero.webp) for the
 * homepage's big screenshot. Capture the
 * screenshots from the test app with a fictional household (never real data):
 *   node scripts/app-driver.mjs viewport 1600x1035 shot <name>.png
 */
const { app, BrowserWindow } = require("electron");
const fs = require("fs");
const path = require("path");

const SITE = path.resolve(__dirname, "..", "..");
const SRC = path.resolve(process.argv[process.argv.length - 1]);
const W = Number(process.env.WIDTH || 1600);
const H = Math.round((W * 1035) / 1600);
const SUFFIX = process.env.SUFFIX || "";

app.whenReady().then(async () => {
  try {
    const win = new BrowserWindow({ show: false, width: 64, height: 64, webPreferences: { offscreen: true } });
    await win.loadURL("about:blank");
    const pngs = fs.readdirSync(SRC).filter((f) => f.endsWith(".png"));
    for (const f of pngs) {
      const b64 = fs.readFileSync(path.join(SRC, f)).toString("base64");
      const url = await win.webContents.executeJavaScript(`new Promise((ok, fail) => {
        const img = new Image();
        img.onload = () => { const c = document.createElement("canvas"); c.width = ${W}; c.height = ${H};
          const x = c.getContext("2d"); x.imageSmoothingQuality = "high"; x.drawImage(img, 0, 0, ${W}, ${H});
          ok(c.toDataURL("image/webp", 0.86)); };
        img.onerror = () => fail(new Error("png failed"));
        img.src = "data:image/png;base64,${b64}";
      })`);
      const out = path.join(SITE, "screenshots", f.replace(/\.png$/, SUFFIX + ".webp"));
      fs.writeFileSync(out, Buffer.from(url.split(",")[1], "base64"));
      console.log("wrote", path.relative(SITE, out));
    }
  } catch (e) {
    console.error(e);
    process.exitCode = 1;
  }
  app.quit();
});
