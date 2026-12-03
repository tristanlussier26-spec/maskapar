"""Génère le plugin Stream Deck (maskapar.streamDeckPlugin) et le profil XL
(maskapar-XL.streamDeckProfile) à partir de docs/streamdeck-ids.md.
Usage : python scripts/build.py && python scripts/streamdeck.py   (pip install pillow)"""
import os, json, re, zipfile, shutil, uuid
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SD = os.path.join(ROOT, "streamdeck")
PLUG = "com.maskapar.qlc"
PDIR = os.path.join(SD, PLUG + ".sdPlugin")
ACTION = PLUG + ".button"

# ---- widgets du show
W = {}
for line in open(os.path.join(ROOT, "docs", "streamdeck-ids.md"), encoding="utf-8"):
    m = re.match(r"\| (\d+) \| (\w+) \| (.+) \|", line)
    if m: W[m.group(3)] = (int(m.group(1)), m.group(2))

# ---- disposition du Stream Deck XL (8 x 4) : (nom du widget, mode, valeur, titre, couleur)
COL = {"Rouge":"#e8251a","Vert":"#1e9e4a","Bleu":"#1f4fff","Ambre":"#ff8a00","Magenta":"#ff00b4",
       "Cyan":"#00c8ff","Blanc":"#d8d8d8","Mauve":"#8200ff"}
FXC, SAL, FOH, PAR = "#5b2a86", "#1d6b6b", "#7a5a00", "#333a44"
layout = [
 [(n, "bouton", 255, n, COL[n]) for n in ["Rouge","Vert","Bleu","Ambre","Magenta","Cyan","Blanc","Mauve"]],
 [("Scène G>D","bouton",255,"Scène\nG>D",FXC),("Vague","bouton",255,"Vague",FXC),("Alterne","bouton",255,"Alterne",FXC),
  ("Arc-en-ciel","bouton",255,"Arc-en-\nciel",FXC),("Respiration","bouton",255,"Respi-\nration",FXC),
  ("Police","bouton",255,"Police",FXC),("Pétillant","bouton",255,"Pétillant",FXC),("Stop / Fixe","bouton",255,"STOP\nfixe","#000000")],
 [("Salle chaud","bouton",255,"Salle\nchaud",SAL),("Salle bleu","bouton",255,"Salle\nbleu",SAL),("Salle blanc","bouton",255,"Salle\nblanc",SAL),
  ("Salle lente","bouton",255,"Salle\nlente",SAL),("Public flash","bouton",255,"Public\nflash","#9aa1ab"),
  ("Public rouge","bouton",255,"Public\nrouge","#9aa1ab"),("Public bleu","bouton",255,"Public\nbleu","#9aa1ab"),
  ("STROBE (tenir)","bouton",255,"STROBE\n(tenir)","#e8251a")],
 [("MOSFiATA","valeur",255,"PAR\n100 %",PAR),("MOSFiATA","valeur",127,"PAR\n50 %",PAR),("MOSFiATA","valeur",0,"PAR\n0",PAR),
  ("Salle","valeur",255,"Salle\n100 %",SAL),("Salle","valeur",0,"Salle\n0",SAL),
  ("FOH max 70%","valeur",89,"FOH\n35 %",FOH),("FOH max 70%","valeur",178,"FOH\n70 %",FOH),("FOH max 70%","valeur",0,"FOH\noff",FOH)],
]

if os.path.exists(SD): shutil.rmtree(SD)
os.makedirs(os.path.join(PDIR, "imgs"))

def icon(name, size, col="#1e9e4a"):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = size // 2 - max(1, size // 12)
    d.ellipse([size//2 - r, size//2 - r, size//2 + r, size//2 + r], fill=col)
    d.ellipse([size//2 - r//3, size//2 - r//3, size//2 + r//3, size//2 + r//3], fill="white")
    im.save(os.path.join(PDIR, "imgs", name))
for base, s in [("plugin", 72), ("category", 28), ("action", 20), ("key", 72)]:
    icon(base + ".png", s); icon(base + "@2x.png", s * 2)

manifest = {
  "Actions": [{"Icon": "imgs/action", "Name": "Bouton QLC+", "UUID": ACTION,
               "States": [{"Image": "imgs/key"}], "SupportedInMultiActions": True,
               "PropertyInspectorPath": "pi.html",
               "Tooltip": "Appuie sur un bouton ou règle un slider de la Virtual Console QLC+"}],
  "Author": "maskapar", "Category": "maskapar", "CategoryIcon": "imgs/category",
  "CodePath": "plugin.html", "Description": "Contrôle le show maskapar dans QLC+ (WebSocket, port 9999).",
  "Icon": "imgs/plugin", "Name": "maskapar QLC+", "Version": "1.0.0", "SDKVersion": 2,
  "OS": [{"Platform": "windows", "MinimumVersion": "10"}, {"Platform": "mac", "MinimumVersion": "10.15"}],
  "Software": {"MinimumVersion": "5.0"}, "URL": "https://github.com/tristanlussier26-spec/maskapar"}
json.dump(manifest, open(os.path.join(PDIR, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

PLUGIN_JS = r"""
const QLC_URL='ws://127.0.0.1:9999/qlcplusWS';
let sd=null, uuid=null, qlc=null, keys={}, values={}, retry=null;
const send=o=>{try{sd&&sd.readyState===1&&sd.send(JSON.stringify(o))}catch(e){}};
function face(ctx){
  const k=keys[ctx]; if(!k) return; const s=k.settings||{};
  const on=(s.mode||'bouton')==='bouton' ? (values[s.id]||0)>0 : String(values[s.id])===String(s.value);
  const up=qlc&&qlc.readyState===1, col=s.color||'#333a44';
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="144" height="144"><rect width="144" height="144" fill="#000"/>`
   +`<rect x="6" y="6" width="132" height="132" rx="18" fill="${col}" opacity="${on?1:0.45}"/>`
   +(on?`<rect x="6" y="6" width="132" height="132" rx="18" fill="none" stroke="#fff" stroke-width="8"/>`:'')
   +(up?'':`<circle cx="124" cy="20" r="10" fill="#e8251a"/>`)+`</svg>`;
  send({event:'setImage',context:ctx,payload:{image:'data:image/svg+xml;charset=utf8,'+encodeURIComponent(svg),target:0}});
}
const faces=()=>Object.keys(keys).forEach(face);
function connectQLC(){
  clearTimeout(retry);
  try{ qlc=new WebSocket(QLC_URL); }catch(e){ retry=setTimeout(connectQLC,3000); return; }
  qlc.onopen=()=>{ faces(); };
  qlc.onclose=()=>{ faces(); retry=setTimeout(connectQLC,3000); };
  qlc.onerror=()=>{};
  qlc.onmessage=e=>{ const p=String(e.data).split('|');
    if(/^\d+$/.test(p[0]) && p.length>=3){ values[p[0]]=p[p.length-1]; faces(); } };
}
function qsend(msg,ctx){ if(qlc&&qlc.readyState===1){ qlc.send(msg); return true; }
  send({event:'showAlert',context:ctx}); return false; }
function connectElgatoStreamDeckSocket(port,pluginUUID,registerEvent,info){
  uuid=pluginUUID; sd=new WebSocket('ws://127.0.0.1:'+port);
  sd.onopen=()=>{ send({event:registerEvent,uuid:pluginUUID}); connectQLC(); };
  sd.onmessage=e=>{ const m=JSON.parse(e.data), c=m.context, s=(m.payload&&m.payload.settings)||{};
    switch(m.event){
      case 'willAppear': keys[c]={settings:s}; face(c); break;
      case 'willDisappear': delete keys[c]; break;
      case 'didReceiveSettings': keys[c]={settings:s}; face(c); break;
      case 'keyDown': { if(!s.id){ send({event:'showAlert',context:c}); break; }
        if((s.mode||'bouton')==='valeur'){ if(qsend(s.id+'|'+(s.value||0),c)){ values[s.id]=String(s.value||0); faces(); } }
        else qsend(s.id+'|255',c); break; }
      case 'keyUp': if(s.id && (s.mode||'bouton')!=='valeur') qsend(s.id+'|0',c); break;
    } };
}
"""
open(os.path.join(PDIR, "plugin.html"), "w", encoding="utf-8").write(
    "<!DOCTYPE html><html><head><meta charset='utf-8'><title>maskapar</title></head><body><script>" + PLUGIN_JS + "</script></body></html>")

WLIST = json.dumps([{"id": i, "type": t, "name": n} for n, (i, t) in sorted(W.items(), key=lambda x: x[1][0])], ensure_ascii=False)
PI = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>maskapar</title><style>
body{background:#2d2d2d;color:#d8d8d8;font:13px system-ui,sans-serif;margin:0;padding:10px}
label{display:block;margin:10px 0 4px;color:#9aa1ab}select,input{width:100%;box-sizing:border-box;background:#3d3d3d;color:#fff;border:1px solid #555;border-radius:4px;padding:6px;font:inherit}
.row{display:flex;gap:8px}.row>*{flex:1}small{color:#9aa1ab;display:block;margin-top:10px;line-height:1.4}
</style></head><body>
<label for="w">Widget QLC+</label><select id="w"></select>
<div class="row"><div><label for="m">Action</label><select id="m"><option value="bouton">Appuyer (bouton)</option><option value="valeur">Mettre une valeur (slider)</option></select></div>
<div><label for="v">Valeur 0-255</label><input id="v" type="number" min="0" max="255" value="255"></div></div>
<label for="c">Couleur de la touche</label><input id="c" type="color" value="#333a44">
<small>QLC+ doit être ouvert avec l'accès web (-w), WebSocket sur le port 9999. Point rouge sur la touche = QLC+ pas joint.<br>Le slider FOH est bloqué à 70 % (178) dans QLC+.</small>
<script>
const W=__WLIST__; let sd,ctx,st={};
const $=id=>document.getElementById(id);
$('w').innerHTML='<option value="">— choisir —</option>'+W.map(w=>`<option value="${w.id}">${w.id} · ${w.type} · ${w.name.replace(/</g,'&lt;')}</option>`).join('');
function save(){ const w=W.find(x=>String(x.id)===$('w').value);
  st={id:$('w').value,mode:$('m').value,value:Math.max(0,Math.min(255,parseInt($('v').value)||0)),color:$('c').value,name:w?w.name:''};
  if(w&&w.type==='Slider'&&st.mode==='bouton'){ st.mode='valeur'; $('m').value='valeur'; }
  sd.send(JSON.stringify({event:'setSettings',context:ctx,payload:st})); }
['w','m','v','c'].forEach(i=>$(i).addEventListener('change',save));
function connectElgatoStreamDeckSocket(port,uuid,reg,info,act){
  ctx=uuid; const a=JSON.parse(act||'{}'); st=(a.payload&&a.payload.settings)||{};
  if(st.id) $('w').value=st.id; if(st.mode) $('m').value=st.mode; if(st.value!=null) $('v').value=st.value; if(st.color) $('c').value=st.color;
  sd=new WebSocket('ws://127.0.0.1:'+port); sd.onopen=()=>sd.send(JSON.stringify({event:reg,uuid}));
}
</script></body></html>""".replace("__WLIST__", WLIST)
open(os.path.join(PDIR, "pi.html"), "w", encoding="utf-8").write(PI)

def zipdir(src, out, arcroot):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, fs in os.walk(src):
            for f in fs:
                p = os.path.join(d, f)
                z.write(p, os.path.join(arcroot, os.path.relpath(p, src)))
zipdir(PDIR, os.path.join(SD, "maskapar.streamDeckPlugin"), PLUG + ".sdPlugin")

# ---- profil XL (8 colonnes x 4 rangées)
acts = {}
for r, row in enumerate(layout):
    for c, (wname, mode, val, title, col) in enumerate(row):
        wid = W[wname][0]
        acts["%d,%d" % (c, r)] = {"Name": "Bouton QLC+", "UUID": ACTION, "State": 0,
            "Settings": {"id": str(wid), "mode": mode, "value": val, "color": col, "name": wname},
            "States": [{"Title": title, "ShowTitle": True, "TitleAlignment": "middle", "FontSize": "12", "TitleColor": "#ffffff"}]}
prof = {"Actions": acts, "DeviceModel": "20GAT9901", "DeviceUUID": "", "Name": "maskapar", "Version": "1.0"}
pid = str(uuid.uuid5(uuid.NAMESPACE_URL, "maskapar-xl")).upper()
tmp = os.path.join(SD, "_profile", pid + ".sdProfile"); os.makedirs(tmp)
json.dump(prof, open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
zipdir(tmp, os.path.join(SD, "maskapar-XL.streamDeckProfile"), pid + ".sdProfile")
shutil.rmtree(os.path.join(SD, "_profile"))
print("OK :", len(acts), "touches,", len(W), "widgets")
