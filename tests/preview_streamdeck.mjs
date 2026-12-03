// Génère un aperçu 8x4 du Stream Deck XL (touches éteintes, puis « allumées ») : node preview_streamdeck.mjs out.html
import vm from 'node:vm'; import fs from 'node:fs'; import path from 'node:path'; import { execSync } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), PLUG = path.join(ROOT, 'streamdeck', 'com.maskapar.qlc.sdPlugin');
const code = fs.readFileSync(path.join(PLUG, 'plugin.html'), 'utf8').match(/<script>([\s\S]*)<\/script>/)[1];
const sb = { console, encodeURIComponent, JSON, Number, Object, String, Math, parseInt }; vm.createContext(sb); vm.runInContext(code, sb);
const prof = JSON.parse(execSync(`unzip -p "${path.join(PLUG, 'profiles', 'maskapar-XL.streamDeckProfile')}" "*/manifest.json"`).toString());
const deck = on => { let h = '<div class="deck">'; for (let r = 0; r < 4; r++) for (let c = 0; c < 8; c++) { const a = prof.Actions[c + ',' + r]; h += '<div class="k">' + sb.faceSVG(a.Settings, on, true) + '</div>'; } return h + '</div>'; };
fs.writeFileSync(process.argv[2] || '/tmp/deck.html', `<!doctype html><meta charset=utf-8><style>body{margin:0;background:#050607;font:600 14px Arial;color:#8a93a0;padding:16px}.deck{display:grid;grid-template-columns:repeat(8,96px);gap:10px;background:#0c0e12;padding:14px;border-radius:14px;width:max-content;margin-bottom:6px}.k svg{width:96px;height:96px;display:block;border-radius:12px}</style>Touches éteintes (repos)${deck(false)}<br>Touches allumées (actives)${deck(true)}`);
