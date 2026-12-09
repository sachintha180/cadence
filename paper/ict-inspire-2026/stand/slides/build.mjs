// pptxgenjs lives outside the repo: set DECKBUILD to the folder where `npm install pptxgenjs` was run.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { readFileSync, mkdirSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const deckBuild = process.env.DECKBUILD
  ?? "C:/Users/SACHIN~1.SEN/AppData/Local/Temp/claude/112f3925b865d274/e07d2bd4-89cc-478f-ab41-ca3defa11281/scratchpad/deckbuild";
const pptxgen = createRequire(join(deckBuild, "x.js"))("pptxgenjs");

const root = join(here, "..", "..");
const typst = (args) => execFileSync("typst", ["compile", "--root", root, ...args], { cwd: here, stdio: "inherit" });

const slides = JSON.parse(readFileSync(join(here, "slides.json"), "utf8"));
const only = process.argv[2];
if (only && !slides.some((s) => s.id === only)) throw new Error(`unknown slide id: ${only}`);

mkdirSync(join(here, "png"), { recursive: true });
for (const s of slides) {
  const png = join(here, "png", `${s.id}.png`);
  if (only && s.id !== only && existsSync(png)) continue;
  typst(["--format", "png", "--ppi", "200", join(here, `${s.id}.typ`), png]);
}

const BOX = { x: 0.9165, y: 1.55, w: 11.5, h: 5.2 };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";

for (const s of slides) {
  const png = join(here, "png", `${s.id}.png`);
  const buf = readFileSync(png);
  const wIn = buf.readUInt32BE(16) / 200;
  const hIn = buf.readUInt32BE(20) / 200;
  const scale = Math.min(BOX.w / wIn, BOX.h / hIn);
  if (scale < 0.999) console.warn(`WARN ${s.id}: scaled to ${(scale * 100).toFixed(1)} percent, text is below its designed size`);
  const w = wIn * scale;
  const h = hIn * scale;

  const slide = pres.addSlide();
  slide.background = { color: "FFFFFF" };
  slide.addText(s.title, {
    x: 0.6, y: 0.4, w: 12.1, h: 0.9, margin: 0, align: "left", valign: "middle",
    fontFace: "Times New Roman", fontSize: 36, color: "1F3A5F", isTextBox: true,
  });
  if (s.label) {
    slide.addText(s.label, {
      x: 0.6, y: 0.12, w: 12.1, h: 0.4, margin: 0, align: "left", valign: "middle",
      fontFace: "Times New Roman", fontSize: 20, bold: true, color: "B4531A", isTextBox: true,
    });
  }
  slide.addImage({
    path: png, x: BOX.x + (BOX.w - w) / 2, y: BOX.y + (BOX.h - h) / 2, w, h, altText: s.title,
  });
  slide.addNotes(s.notes);
}

await pres.writeFile({ fileName: join(here, "cadence-measures.pptx") });
typst([join(here, "phone.typ"), join(here, "cadence-measures.pdf")]);
console.log("wrote cadence-measures.pptx and cadence-measures.pdf");
