// Records the landing-page hero video and product stills from the demo server.
//
// The demo server (scripts/demo/serve.py) runs the real web UI against a
// synthetic dataset on 127.0.0.1:8790. This script restarts it before each
// theme so every take starts from the same idle state, drives the UI with a
// visible synthetic cursor, captures 2x frames over the Chrome DevTools
// screencast, and encodes them with ffmpeg at their real timestamps.
//
//   cd scripts/demo && npm install && node record.mjs            # both themes, hero and stills
//   node record.mjs --themes dark --only hero                       # one theme, one part
//
// Outputs land in site/public/media (hero-*.mp4/webm, posters) and
// site/public/media/stills (<page>-<theme>.webp: run, filters, shortlist,
// outreach, tailoring, findings, profile, templates).

import { chromium } from "playwright";
import { execFileSync, execSync, spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, "../..");
const BASE = "http://127.0.0.1:8790";
const PORT = 8790;
const MEDIA = path.join(REPO, "site/public/media");
const STILLS = path.join(MEDIA, "stills");
const WORK = path.join(REPO, "data/demo/recording");
const VIEWPORT = { width: 1280, height: 800 };
const SCALE = 2;

const args = process.argv.slice(2);
const option = (name, fallback) => {
  const at = args.indexOf(`--${name}`);
  return at >= 0 ? args[at + 1] : fallback;
};
const THEMES = option("themes", "dark,light").split(",");
const ONLY = option("only", "all"); // all | hero | stills | encode
const CRF = Number(option("crf", "20"));
const AV1_CRF = Number(option("av1-crf", "36"));

// --- the demo server -----------------------------------------------------------

function demoPids() {
  let out = "";
  try {
    out = execSync(`lsof -t -nP -iTCP:${PORT} -sTCP:LISTEN`).toString();
  } catch {
    return [];
  }
  return out.split("\n").filter(Boolean).map(Number);
}

async function restartServer() {
  for (const pid of demoPids()) {
    const command = execSync(`ps -o command= -p ${pid}`).toString();
    // Only ever the demo server: 8765 and 5173 belong to the real app.
    if (!command.includes("scripts/demo/serve.py")) {
      throw new Error(`port ${PORT} is held by something else: ${command.trim()}`);
    }
    process.kill(pid, "SIGTERM");
  }
  for (let i = 0; i < 50 && demoPids().length; i++) await sleep(200);
  const python = path.join(REPO, ".venv/bin/python");
  const log = path.join(REPO, "data/demo/serve.log");
  const child = spawn(
    "/bin/sh",
    ["-c", `nohup "${python}" "${path.join(REPO, "scripts/demo/serve.py")}" --no-build >> "${log}" 2>&1 &`],
    { cwd: REPO, detached: true, stdio: "ignore" },
  );
  child.unref();
  for (let i = 0; i < 600; i++) {
    try {
      const response = await fetch(`${BASE}/api/runs/current`);
      if (response.ok) return;
    } catch {
      /* not up yet */
    }
    await sleep(250);
  }
  throw new Error("the demo server did not come up");
}

// --- the page --------------------------------------------------------------------

// A cursor the viewer can follow. Hidden until the first move.
function installCursor() {
  const tipX = 3;
  const tipY = 2;
  const make = () => {
    if (document.getElementById("__demo_cursor")) return;
    const cursor = document.createElement("div");
    cursor.id = "__demo_cursor";
    cursor.innerHTML =
      '<svg width="24" height="30" viewBox="0 0 24 30" xmlns="http://www.w3.org/2000/svg">' +
      '<path d="M3 2 L3 23.5 L8.6 18.4 L12.4 27.2 L16.3 25.5 L12.6 16.9 L20 16.9 Z" ' +
      'fill="#0b0b0f" stroke="#ffffff" stroke-width="1.7" stroke-linejoin="round"/></svg>';
    Object.assign(cursor.style, {
      position: "fixed",
      left: "0px",
      top: "0px",
      width: "24px",
      height: "30px",
      pointerEvents: "none",
      zIndex: "2147483647",
      opacity: "0",
      transform: "translate(-200px, -200px)",
      transition: "opacity 200ms ease",
      filter: "drop-shadow(0 1px 1.5px rgba(0,0,0,0.35))",
      willChange: "transform, opacity",
    });
    document.documentElement.appendChild(cursor);
  };
  const state = { x: -200, y: -200 };
  const el = () => {
    make();
    return document.getElementById("__demo_cursor");
  };
  const place = (x, y) => {
    state.x = x;
    state.y = y;
    el().style.transform = `translate(${x - tipX}px, ${y - tipY}px)`;
  };
  window.__cursor = {
    show(x, y) {
      place(x, y);
      el().style.opacity = "1";
    },
    hide() {
      el().style.opacity = "0";
    },
    move(x, y, ms) {
      const sx = state.x;
      const sy = state.y;
      const start = performance.now();
      return new Promise((resolve) => {
        const step = (now) => {
          const t = Math.min(1, (now - start) / ms);
          const eased = 1 - Math.pow(1 - t, 3);
          place(sx + (x - sx) * eased, sy + (y - sy) * eased);
          if (t < 1) requestAnimationFrame(step);
          else resolve();
        };
        requestAnimationFrame(step);
      });
    },
    press() {
      const ring = document.createElement("div");
      Object.assign(ring.style, {
        position: "fixed",
        left: `${state.x - 14}px`,
        top: `${state.y - 14}px`,
        width: "28px",
        height: "28px",
        borderRadius: "50%",
        border: "2px solid rgba(110, 120, 255, 0.85)",
        pointerEvents: "none",
        zIndex: "2147483646",
      });
      document.documentElement.appendChild(ring);
      ring
        .animate(
          [
            { transform: "scale(0.35)", opacity: 0.9 },
            { transform: "scale(1.25)", opacity: 0 },
          ],
          { duration: 420, easing: "cubic-bezier(.2,.7,.3,1)" },
        )
        .finished.then(() => ring.remove());
      const svg = el().querySelector("svg");
      svg.animate([{ transform: "scale(1)" }, { transform: "scale(0.86)" }, { transform: "scale(1)" }], {
        duration: 200,
        easing: "ease-out",
      });
    },
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", make);
  else make();
}

async function openPage(browser, theme) {
  const context = await browser.newContext({
    viewport: VIEWPORT,
    deviceScaleFactor: SCALE,
    colorScheme: theme,
  });
  // The UI keeps its colour mode in localStorage["jh-mode"] and reads it on load.
  await context.addInitScript((mode) => {
    try {
      localStorage.setItem("jh-mode", mode);
    } catch {
      /* ignore */
    }
  }, theme);
  await context.addInitScript(installCursor);
  const page = await context.newPage();
  return { context, page };
}

async function settle(page, ms = 600) {
  await page.waitForLoadState("networkidle").catch(() => undefined);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(ms);
}

async function glideTo(page, locator, { ms = 420, offset } = {}) {
  await locator.scrollIntoViewIfNeeded();
  const box = await locator.boundingBox();
  if (!box) throw new Error(`no box for ${locator}`);
  const x = offset ? box.x + offset.x : box.x + box.width / 2;
  const y = offset ? box.y + offset.y : box.y + box.height / 2;
  await page.evaluate(([cx, cy, duration]) => window.__cursor.move(cx, cy, duration), [x, y, ms]);
  await page.mouse.move(x, y);
  return { x, y };
}

async function click(page, locator, options = {}) {
  const { x, y } = await glideTo(page, locator, options);
  await page.waitForTimeout(90);
  await page.evaluate(() => window.__cursor.press());
  await page.mouse.down();
  await page.waitForTimeout(60);
  await page.mouse.up();
  return { x, y };
}

async function smoothScroll(page, top, ms = 700) {
  await page.evaluate(
    ([target, duration]) =>
      new Promise((resolve) => {
        const from = window.scrollY;
        const start = performance.now();
        const step = (now) => {
          const t = Math.min(1, (now - start) / duration);
          const eased = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
          window.scrollTo(0, from + (target - from) * eased);
          if (t < 1) requestAnimationFrame(step);
          else resolve();
        };
        requestAnimationFrame(step);
      }),
    [top, ms],
  );
}

async function topOf(page, selector) {
  return page.evaluate((sel) => {
    const node = document.querySelector(sel);
    return node ? node.getBoundingClientRect().top + window.scrollY : 0;
  }, selector);
}

async function waitForRun(page, predicate, timeout = 30000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const state = await page.evaluate(async () => (await fetch("/api/runs/current")).json());
    if (predicate(state)) return state;
    await page.waitForTimeout(100);
  }
  throw new Error("timed out waiting for the run");
}

// --- capture ---------------------------------------------------------------------

class Screencast {
  constructor(page, dir) {
    this.page = page;
    this.dir = dir;
    this.frames = [];
  }

  async start() {
    fs.rmSync(this.dir, { recursive: true, force: true });
    fs.mkdirSync(this.dir, { recursive: true });
    this.client = await this.page.context().newCDPSession(this.page);
    this.client.on("Page.screencastFrame", async (frame) => {
      const file = path.join(this.dir, `f${String(this.frames.length).padStart(5, "0")}.jpg`);
      fs.writeFileSync(file, Buffer.from(frame.data, "base64"));
      this.frames.push({ file, ts: frame.metadata.timestamp });
      try {
        await this.client.send("Page.screencastFrameAck", { sessionId: frame.sessionId });
      } catch {
        /* stopped */
      }
    });
    await this.client.send("Page.startScreencast", {
      format: "jpeg",
      quality: 95,
      maxWidth: VIEWPORT.width * SCALE,
      maxHeight: VIEWPORT.height * SCALE,
      everyNthFrame: 1,
    });
  }

  async stop() {
    const end = Date.now() / 1000;
    await this.client.send("Page.stopScreencast");
    await sleep(200);
    return end;
  }

  // An ffconcat list that shows every frame for as long as it was on screen.
  writeList(end) {
    const frames = this.frames;
    const lines = ["ffconcat version 1.0"];
    for (let i = 0; i < frames.length; i++) {
      const next = i + 1 < frames.length ? frames[i + 1].ts : end;
      const duration = Math.max(0.001, next - frames[i].ts);
      lines.push(`file '${path.basename(frames[i].file)}'`, `duration ${duration.toFixed(4)}`);
    }
    // The last frame again, briefly: without it the final hold is dropped, and
    // without its own duration the repeat inherits the hold and doubles it.
    lines.push(`file '${path.basename(frames[frames.length - 1].file)}'`, "duration 0.0334");
    const list = path.join(this.dir, "frames.ffconcat");
    fs.writeFileSync(list, lines.join("\n") + "\n");
    return { list, seconds: end - frames[0].ts };
  }
}

function ffmpeg(argv) {
  execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", ...argv], {
    stdio: "inherit",
    env: { ...process.env, SVT_LOG: "1" },
  });
}

// Chrome's JPEG frames are full-range BT.601; the video is limited-range BT.709.
const VF =
  "fps=30,scale=1920:1200:flags=lanczos:in_range=full:out_range=tv:" +
  "in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p";
const TAGS = ["-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
  "-color_primaries", "bt709", "-color_trc", "bt709"];

function encode(theme) {
  const dir = path.join(WORK, `hero-${theme}`);
  const list = path.join(dir, "frames.ffconcat");
  const vf = VF;
  // The concat demuxer stretches the end of a variable-rate list, so the
  // output is cut to the length the frames were actually on screen.
  const total = fs
    .readFileSync(list, "utf8")
    .split("\n")
    .filter((line) => line.startsWith("duration "))
    .reduce((sum, line) => sum + Number(line.slice(9)), 0);
  const length = ["-t", total.toFixed(3)];
  const mp4 = path.join(MEDIA, `hero-${theme}.mp4`);
  ffmpeg([
    "-f", "concat", "-safe", "0", "-i", list,
    "-vf", vf, "-c:v", "libx264", "-preset", "veryslow", "-crf", String(CRF),
    "-profile:v", "high", ...TAGS, ...length, "-movflags", "+faststart", "-an", mp4,
  ]);
  const webm = path.join(MEDIA, `hero-${theme}.webm`);
  ffmpeg([
    "-f", "concat", "-safe", "0", "-i", list,
    "-vf", vf, "-c:v", "libsvtav1", "-preset", "4", "-crf", String(AV1_CRF),
    "-g", "300", ...TAGS, ...length, "-an", webm,
  ]);
  const posterPng = path.join(dir, "poster.png");
  ffmpeg(["-i", path.join(dir, "f00000.jpg"), "-vf", "scale=1920:1200:flags=lanczos", posterPng]);
  execFileSync("cwebp", ["-quiet", "-q", "85", posterPng, "-o", path.join(MEDIA, `hero-${theme}-poster.webp`)]);
  // A WebM larger than the MP4 is no use as the first source.
  if (fs.statSync(webm).size >= fs.statSync(mp4).size) fs.rmSync(webm);
  const seconds = execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4])
    .toString()
    .trim();
  console.log(`hero-${theme}: ${Number(seconds).toFixed(1)}s, mp4 ${fs.statSync(mp4).size} bytes`);
}

// --- the hero ----------------------------------------------------------------------

async function hero(browser, theme) {
  const { context, page } = await openPage(browser, theme);
  await page.goto(BASE + "/", { waitUntil: "networkidle" });
  await settle(page, 900);

  const cast = new Screencast(page, path.join(WORK, `hero-${theme}`));
  await cast.start();
  const t0 = Date.now();
  const mark = (label) => console.log(`  ${((Date.now() - t0) / 1000).toFixed(1)}s ${label}`);
  await page.waitForTimeout(1200);

  // 1. Start the run.
  const start = page.getByRole("button", { name: "Start run" });
  const startBox = await start.boundingBox();
  await page.evaluate(([x, y]) => window.__cursor.show(x, y), [startBox.x - 260, startBox.y + 230]);
  await page.waitForTimeout(150);
  await click(page, start);
  // Off the buttons, so Pause and Stop do not sit under a hover.
  await page.waitForTimeout(120);
  await page.evaluate(([x, y]) => window.__cursor.move(x, y, 450), [startBox.x - 120, startBox.y + 300]);
  await page.mouse.move(startBox.x - 120, startBox.y + 300);
  await page.evaluate(() => window.__cursor.hide());

  mark("clicked start");
  // 2. Sync fills the source rail; rank and the gate fill their panels below.
  await waitForRun(page, (state) => state.phase === "rank", 20000);
  const pipelineTop = await topOf(page, ".pipeline");
  await smoothScroll(page, pipelineTop - 12, 800);
  await waitForRun(page, (state) => state.phase === "gate", 10000);
  await page.waitForTimeout(500);
  const gateTop = await page.evaluate(() => {
    const heads = [...document.querySelectorAll(".panel-head h2")];
    const gate = heads.find((node) => node.textContent === "Fit gate");
    return gate ? gate.closest(".panel").getBoundingClientRect().top + window.scrollY : 0;
  });
  if (gateTop) await smoothScroll(page, gateTop - 360, 900);
  await waitForRun(page, (state) => !state.running && state.outcome === "completed", 20000);
  await page.waitForTimeout(500);

  mark("run complete");
  // 3. Back up to the shortlist panel and open it.
  await smoothScroll(page, 0, 700);
  const open = page.getByRole("link", { name: "Open shortlist" });
  const openBox = await open.boundingBox();
  await page.evaluate(([x, y]) => window.__cursor.show(x, y), [openBox.x - 180, openBox.y + 160]);
  await page.waitForTimeout(120);
  await click(page, open);
  await page.waitForSelector(".shortlist-table");
  await page.waitForTimeout(1500);

  mark("shortlist open");
  // 4. Pick three jobs and tailor them.
  const boxes = page.locator(".shortlist-table tbody tr:not(.cutrow) td.pick input[type=checkbox]");
  for (let i = 0; i < 3; i++) {
    await click(page, boxes.nth(i), { ms: i ? 260 : 400 });
    await page.waitForTimeout(100);
  }
  await page.waitForTimeout(120);
  await click(page, page.getByRole("button", { name: "Tailor selected" }), { ms: 450 });
  const go = page.getByRole("button", { name: /^Tailor 3 CVs$/ });
  await go.waitFor();
  await page.waitForSelector(".tpl-pick img");
  await page.waitForTimeout(300);
  await click(page, go, { ms: 420 });

  mark("tailoring started");
  // 5. The batch: queued, running, approved.
  await page.waitForSelector(".jobs .job");
  await page.waitForTimeout(400);
  await page.evaluate(() => window.__cursor.move(window.innerWidth - 120, window.innerHeight - 90, 700));
  await page.evaluate(() => window.__cursor.hide());
  await page.waitForFunction(
    () => {
      const rows = [...document.querySelectorAll(".jobs .job")];
      return rows.length === 3 && rows.every((row) => row.dataset.state === "approved");
    },
    null,
    { timeout: 30000, polling: 100 },
  );
  // Let the "Review and revise" buttons land before the hold.
  await page.waitForTimeout(400);

  mark("batch approved");
  // 6. A calm end frame.
  await page.waitForTimeout(1500);
  const end = await cast.stop();
  const { seconds } = cast.writeList(end);
  console.log(`hero-${theme}: captured ${seconds.toFixed(1)}s in ${cast.frames.length} frames`);
  encode(theme);
  await context.close();
}

// --- stills ------------------------------------------------------------------------

async function still(page, name, theme) {
  const png = path.join(WORK, `${name}-${theme}.png`);
  await page.evaluate(() => window.__cursor && window.__cursor.hide());
  await page.waitForTimeout(250);
  await page.screenshot({ path: png });
  execFileSync("cwebp", ["-quiet", "-q", "85", png, "-o", path.join(STILLS, `${name}-${theme}.webp`)]);
}

async function stills(browser, theme) {
  const { context, page } = await openPage(browser, theme);

  // Run: the finished run, with the pipeline strip and the rank panel.
  await page.goto(BASE + "/", { waitUntil: "networkidle" });
  await settle(page);
  const pipelineTop = await topOf(page, ".pipeline");
  await page.evaluate((top) => window.scrollTo(0, top), pipelineTop - 12);
  await page.waitForTimeout(300);
  await still(page, "run", theme);

  // Filters: the panel opened on the Run page.
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.locator(".acc-head").first().click();
  await settle(page, 500);
  await still(page, "filters", theme);

  // Shortlist.
  await page.goto(BASE + "/shortlist", { waitUntil: "networkidle" });
  await settle(page);
  await still(page, "shortlist", theme);

  // Outreach, opened on the job whose poster is named.
  const states = await page.evaluate(async () => (await fetch("/api/outreach/states")).json());
  const jobId = Object.keys(states.states)[0];
  await page.goto(`${BASE}/shortlist?job=${jobId}`, { waitUntil: "networkidle" });
  await settle(page, 900);
  await still(page, "outreach", theme);

  // Tailoring: the finished batch from the hero take.
  await page.goto(BASE + "/tailoring", { waitUntil: "networkidle" });
  await settle(page);
  await still(page, "tailoring", theme);

  // Findings: one job whose first cut the reviewer sent back, approved in
  // round two. Its own batch, so the row and its finding carry the screen.
  const live = await (await fetch(`${BASE}/api/runs/current`)).json();
  const caught = live.results.find((row) => row.company === "Bramble AI");
  await tailorAndWait([caught.job_id]);
  await page.goto(BASE + "/tailoring", { waitUntil: "networkidle" });
  await settle(page, 900);
  await still(page, "findings", theme);

  // Profile, with the master CV rendered beside it.
  await page.goto(BASE + "/cv", { waitUntil: "networkidle" });
  await settle(page, 2500);
  await still(page, "profile", theme);

  // Templates, with their thumbnails.
  await page.goto(BASE + "/cv/templates", { waitUntil: "networkidle" });
  await page.waitForFunction(() => [...document.images].every((img) => img.complete && img.naturalWidth > 0));
  await settle(page);
  await still(page, "templates", theme);

  await context.close();
}

// --- main --------------------------------------------------------------------------

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

fs.mkdirSync(STILLS, { recursive: true });
fs.mkdirSync(WORK, { recursive: true });

// The full Chromium build in new headless mode: the headless shell has no PDF
// viewer, and the Profile page shows the master CV as an embedded PDF.
if (ONLY === "encode") {
  // Re-encode the last captured frames without recording again.
  for (const theme of THEMES) encode(theme);
  process.exit(0);
}
const browser = await chromium.launch({ channel: "chromium" });
try {
  for (const theme of THEMES) {
    await restartServer();
    if (ONLY === "all" || ONLY === "hero") await hero(browser, theme);
    if (ONLY === "all" || ONLY === "stills") {
      if (ONLY === "stills") {
        // Stills alone still need a finished run and a finished batch.
        await prepareState();
      }
      await stills(browser, theme);
    }
  }
} finally {
  await browser.close();
  // Leave a fresh demo server behind.
  await restartServer();
}

async function prepareState() {
  await fetch(`${BASE}/api/runs`, { method: "POST" });
  for (;;) {
    const state = await (await fetch(`${BASE}/api/runs/current`)).json();
    if (!state.running && state.outcome === "completed") break;
    await sleep(300);
  }
  const shortlist = (await (await fetch(`${BASE}/api/runs/current`)).json()).results;
  const ids = shortlist.filter((row) => !row.below_bar).slice(0, 3).map((row) => row.job_id);
  await tailorAndWait(ids);
}

async function tailorAndWait(ids) {
  await fetch(`${BASE}/api/tailor`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ job_ids: ids }),
  });
  for (;;) {
    const body = await (await fetch(`${BASE}/api/tailor`)).json();
    if (!body.running) break;
    await sleep(300);
  }
}
