// Teste le VRAI plugin Stream Deck (streamdeck/com.maskapar.qlc.sdPlugin/plugin.html) contre un VRAI QLC+.
// Un faux Stream Deck (serveur WebSocket) envoie les 32 touches du profil XL et simule les appuis.
// Prérequis : QLC+ lancé avec  qlcplus -w -p -o show/Show-PAR.qxw   puis   cd tests && npm i && node test_plugin.mjs
import { WebSocketServer } from 'ws';
import vm from 'node:vm';
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PLUG = path.join(ROOT, 'streamdeck', 'com.maskapar.qlc.sdPlugin');
const html = fs.readFileSync(path.join(PLUG, 'plugin.html'), 'utf8');
const code = html.match(/<script>([\s\S]*)<\/script>/)[1];
const prof = JSON.parse(execSync(`unzip -p "${path.join(PLUG, 'profiles', 'maskapar-XL.streamDeckProfile')}" "*/manifest.json"`).toString());
const sleep = ms => new Promise(r => setTimeout(r, ms));
let ok = 0; const bad = [];
const check = (n, c, i = '') => { if (c) { ok++; console.log('  ok   ', n); } else { bad.push(n); console.log('  ECHEC', n, i); } };

// ---- faux Stream Deck
const wss = new WebSocketServer({ port: 0 });
const port = wss.address().port;
let sdSock = null; const inbox = [];
wss.on('connection', s => { sdSock = s; s.on('message', m => inbox.push(JSON.parse(m.toString()))); });
const sendSD = o => sdSock.send(JSON.stringify(o));

// ---- le plugin tourne dans un contexte isolé avec WebSocket/fetch de Node
const sandbox = { WebSocket, fetch, setTimeout, clearTimeout, setInterval, clearInterval, encodeURIComponent, console, JSON, Number, Object, String, Promise };
vm.createContext(sandbox); vm.runInContext(code, sandbox);
sandbox.connectElgatoStreamDeckSocket(port, 'UUID-TEST', 'registerPlugin', '{}');
await sleep(800);
check('le plugin s\'enregistre auprès du Stream Deck', inbox.some(m => m.event === 'registerPlugin' && m.uuid === 'UUID-TEST'));

// ---- lecture DMX par un 2e client
const q = new WebSocket('ws://127.0.0.1:9999/qlcplusWS'); await new Promise(r => q.onopen = r);
let waiter = null; q.onmessage = e => waiter && waiter(String(e.data));
const dmx = () => new Promise(res => { waiter = t => { const p = t.split('|').slice(2), d = {}; for (let i = 0; i + 2 < p.length + 1; i += 3) d[+p[i]] = +p[i + 1]; res(d); }; q.send('QLC+API|getChannelsValues|1|1|200'); });
const qcmd = m => q.send(m);

// ---- les 32 touches du profil
const ctxOf = {}, settings = {};
for (const [pos, a] of Object.entries(prof.Actions)) { const c = 'ctx-' + pos; ctxOf[a.Settings.name + '|' + a.Settings.value] = c; settings[c] = a.Settings; }
check('profil : 32 touches', Object.keys(prof.Actions).length === 32, Object.keys(prof.Actions).length);
check('profil : DeviceModel XL', prof.DeviceModel === '20GAT9901');
for (const [pos, a] of Object.entries(prof.Actions)) sendSD({ event: 'willAppear', context: 'ctx-' + pos, action: 'com.maskapar.qlc.button', payload: { settings: a.Settings } });
await sleep(2500);

const lastImg = ctx => { const m = [...inbox].reverse().find(x => x.event === 'setImage' && x.context === ctx); return m ? decodeURIComponent(m.payload.image.split(',')[1]) : null; };
const isOn = ctx => (lastImg(ctx) || '').includes('data-on="1"');
const hasRedDot = ctx => (lastImg(ctx) || '').includes('data-offline="1"');
const keyOf = (n, v = 255) => ctxOf[n + '|' + v];
check('chaque touche reçoit une image', Object.keys(settings).every(c => lastImg(c)));
check('QLC+ joint : aucune touche avec le point rouge', Object.keys(settings).every(c => !hasRedDot(c)));
check('le nom est dessiné dans l\'image (pas de setTitle)', !inbox.some(m => m.event === 'setTitle'));
check('chaque touche a un libellé et une icône', Object.values(settings).every(x => x.label && x.icon));
check('aucune touche en alerte au départ', !inbox.some(m => m.event === 'showAlert'));
check('toutes éteintes au départ', Object.keys(settings).every(c => settings[c].mode === 'valeur' || !isOn(c)));

const down = async (n, v = 255) => { sendSD({ event: 'keyDown', context: keyOf(n, v), payload: { settings: settings[keyOf(n, v)] } }); await sleep(250); };
const upk = async (n, v = 255) => { sendSD({ event: 'keyUp', context: keyOf(n, v), payload: { settings: settings[keyOf(n, v)] } }); await sleep(350); };
const tap = async (n, v = 255) => { await down(n, v); await upk(n, v); };

// ---- slider + couleurs (touches « bouton » + « valeur »)
await tap('MOSFiATA', 255); let d = await dmx();
check('touche « PAR 100 % » (valeur) -> dimmers à 255', [1, 11, 21, 41, 51, 61].every(a => d[a] === 255), [1, 11, 21].map(a => d[a]));
check('touche « PAR 100 % » allumée, « PAR 0 » éteinte', isOn(keyOf('MOSFiATA', 255)) && !isOn(keyOf('MOSFiATA', 0)));
await tap('Rouge'); d = await dmx();
check('touche Rouge -> R=255 G=0 B=0', d[2] === 255 && d[3] === 0 && d[4] === 0, [d[2], d[3], d[4]]);
check('touche Rouge allumée (retour d\'état de QLC+)', isOn(keyOf('Rouge')));
await tap('Vert'); d = await dmx();
check('touche Vert -> bascule (solo)', d[2] === 0 && d[3] === 255);
check('Vert allumée et Rouge s\'éteint toute seule (message poussé par QLC+)', isOn(keyOf('Vert')) && !isOn(keyOf('Rouge')), [isOn(keyOf('Vert')), isOn(keyOf('Rouge'))]);
await tap('Vert'); await sleep(300);
check('re-appuyer éteint la touche', !isOn(keyOf('Vert')));

// ---- FOH : valeurs sur le slider limité à 70 %
await tap('FOH max 70%', 178); d = await dmx();
check('touche FOH 70 % -> 178 sur les 3 lekos', [121, 122, 123].every(a => d[a] === 178), [121, 122, 123].map(a => d[a]));
await tap('FOH max 70%', 89); d = await dmx();
check('touche FOH 35 % -> 89, et FOH 70 % s\'éteint', d[121] === 89 && isOn(keyOf('FOH max 70%', 89)) && !isOn(keyOf('FOH max 70%', 178)));
await tap('FOH max 70%', 0); d = await dmx();
check('touche FOH off -> 0', [121, 122, 123].every(a => d[a] === 0));
qcmd(`${(await (async () => { const ids = fs.readFileSync(path.join(ROOT, 'docs', 'streamdeck-ids.md'), 'utf8'); return ids.match(/\| (\d+) \| Slider \| FOH max 70% \|/)[1]; })())}|255`); await sleep(400); d = await dmx();
check('même en forçant 255 sur FOH : plafonné à 178', [121, 122, 123].every(a => d[a] <= 178), [121, 122, 123].map(a => d[a]));
qcmd(`${fs.readFileSync(path.join(ROOT, 'docs', 'streamdeck-ids.md'), 'utf8').match(/\| (\d+) \| Slider \| FOH max 70% \|/)[1]}|0`);
await tap('MOSFiATA', 0);

// ---- STROBE en mode « tenir »
await down('STROBE'); const seen = new Set();
for (let i = 0; i < 30; i++) { const x = await dmx(); seen.add(x[1] + '/' + x[131]); await sleep(30); }
check('STROBE tenu : les PAR clignotent (255/0)', seen.has('255/255') && seen.has('0/0'), [...seen]);
check('touche STROBE allumée pendant qu\'on tient', isOn(keyOf('STROBE')));
await upk('STROBE'); await sleep(300); d = await dmx();
check('STROBE relâché : tout éteint et rien de collé', Object.values(d).every(v => v === 0), Object.entries(d).filter(([k, v]) => v));
check('touche STROBE éteinte au relâchement', !isOn(keyOf('STROBE')));

// ---- chase + STOP TOUT + BLACKOUT
await tap('MOSFiATA', 255); await tap('Vague'); await sleep(300);
check('touche Vague allumée', isOn(keyOf('Vague')));
await tap('STOP TOUT'); await sleep(500);
check('STOP TOUT : la touche Vague s\'éteint', !isOn(keyOf('Vague')));
await tap('BLACKOUT'); await sleep(300);
check('touche BLACKOUT allumée', isOn(keyOf('BLACKOUT')));
await tap('BLACKOUT'); await sleep(300);
check('BLACKOUT rappuyé : touche éteinte', !isOn(keyOf('BLACKOUT')));
await tap('STOP TOUT'); await tap('MOSFiATA', 0); await sleep(3600); d = await dmx();
check('fin : tout à 0', Object.values(d).every(v => v === 0), Object.entries(d).filter(([k, v]) => v));

// ---- résolution par nom : un mauvais numéro dans le profil ne doit pas envoyer l'ordre à un autre bouton
sendSD({ event: 'willAppear', context: 'nom', action: 'x', payload: { settings: { id: '9999', name: 'Rouge', mode: 'bouton', value: 255, color: '#e0201b', label: 'Rouge', icon: 'dot' } } }); await sleep(300);
sendSD({ event: 'keyDown', context: 'nom', payload: { settings: { id: '9999', name: 'Rouge', mode: 'bouton' } } }); await sleep(200);
sendSD({ event: 'keyUp', context: 'nom', payload: { settings: { id: '9999', name: 'Rouge', mode: 'bouton' } } }); await sleep(400); d = await dmx();
check('mauvais numéro mais bon nom : le bouton « Rouge » est quand même activé', d[2] === 255, d[2]);
sendSD({ event: 'keyDown', context: 'nom', payload: { settings: { id: '9999', name: 'Rouge', mode: 'bouton' } } }); await sleep(200);
sendSD({ event: 'keyUp', context: 'nom', payload: { settings: { id: '9999', name: 'Rouge', mode: 'bouton' } } }); await sleep(400);

// ---- touche sans widget -> alerte ; et alerte si QLC+ injoignable
sendSD({ event: 'willAppear', context: 'vide', action: 'com.maskapar.qlc.button', payload: { settings: {} } }); await sleep(200);
sendSD({ event: 'keyDown', context: 'vide', payload: { settings: {} } }); await sleep(200);
check('touche non configurée : showAlert', inbox.some(m => m.event === 'showAlert' && m.context === 'vide'));
check('aucune alerte sur les 32 vraies touches', !inbox.some(m => m.event === 'showAlert' && m.context !== 'vide'));

console.log(`\n${ok} tests ok, ${bad.length} échecs`); bad.forEach(b => console.log('  -', b));
process.exit(bad.length ? 1 : 0);
