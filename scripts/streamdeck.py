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

# ---- disposition du Stream Deck XL (8 x 4) : (widget, mode, valeur, libellé, couleur, icône, niveau 0-1)
# Mêmes couleurs que la Virtual Console de QLC+ (scripts/build.py).
COL = {"Rouge":"#e0201b","Vert":"#12b84a","Bleu":"#1e4fe0","Ambre":"#ff7a00","Magenta":"#ff1fb4","Cyan":"#12d6f2","Blanc":"#f2f2f2"}
CH, FX1, FX2, FX3, FX4, FX5, SAL = "#2a6f97", "#7b2cbf", "#1f9d8a", "#b5179e", "#e09f1f", "#4361ee", "#d9731a"
def B(n, lab, col, ico, mode="bouton"): return (n, mode, 255, lab, col, ico, 1)
def V(n, val, lab, col, ico, hi=255): return (n, "valeur", val, lab, col, ico, round(val / hi, 3))
layout = [
 [B(n, n, COL[n], "dot") for n in ["Rouge","Vert","Bleu","Ambre","Magenta","Cyan","Blanc"]] + [B("BLACKOUT","BLACKOUT","#7d8696","power")],
 [B("Scène G>D","Scène\nG>D",CH,"chase"), B("Vague","Vague",CH,"wave"), B("Alterne","Alterne",CH,"alt"),
  B("Arc-en-ciel","Arc-en-ciel",FX1,"rainbow"), B("Respiration","Respiration",FX2,"breath"),
  B("Police","Police",FX3,"police"), B("Pétillant","Pétillant",FX4,"spark"), B("STOP TOUT","STOP\nTOUT","#c1121f","stop")],
 [B("Salle chaud","Salle\nchaud","#d9731a","house"), B("Salle bleu","Salle\nbleu","#1f5fd6","house"), B("Salle blanc","Salle\nblanc","#d8d8d8","house"),
  B("Salle lente","Salle\nlente",FX5,"house"), B("Public flash","Public\nflash","#f2f2f2","people"),
  B("Public rouge","Public\nrouge","#d62828","people"), B("Public bleu","Public\nbleu","#1f5fd6","people"), B("STROBE","STROBE","#f4f4f4","strobe","maintenir")],
 [V("MOSFiATA",255,"PAR\n100 %","#f5b800","level"), V("MOSFiATA",127,"PAR\n50 %","#f5b800","level"), V("MOSFiATA",0,"PAR\n0 %","#f5b800","level"),
  V("Salle",255,"Salle\n100 %","#12b8a6","level"), V("Salle",0,"Salle\n0 %","#12b8a6","level"),
  V("FOH max 70%",89,"FOH\n35 %","#d9a921","spot",178), V("FOH max 70%",178,"FOH\n70 %","#d9a921","spot",178), V("FOH max 70%",0,"FOH\noff","#d9a921","spot",178)],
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
  "$schema": "https://schemas.elgato.com/streamdeck/plugins/manifest.json",
  "Actions": [{"Icon": "imgs/action", "Name": "Bouton QLC+", "UUID": ACTION,
               "Controllers": ["Keypad"], "States": [{"Image": "imgs/key"}], "SupportedInMultiActions": True,
               "PropertyInspectorPath": "pi.html",
               "Tooltip": "Appuie sur un bouton ou règle un slider de la Virtual Console QLC+"}],
  "Author": "maskapar", "Category": "maskapar", "CategoryIcon": "imgs/category",
  "CodePath": "plugin.html", "Description": "Contrôle le show maskapar dans QLC+ (WebSocket, port 9999).",
  "Icon": "imgs/plugin", "Name": "maskapar QLC+",
  "OS": [{"Platform": "windows", "MinimumVersion": "10"}, {"Platform": "mac", "MinimumVersion": "12"}],
  "Profiles": [{"Name": "profiles/maskapar-XL", "DeviceType": 2, "AutoInstall": True, "DontAutoSwitchWhenInstalled": False, "Readonly": False}],
  "SDKVersion": 2, "Software": {"MinimumVersion": "6.4"},
  "UUID": PLUG, "Version": "1.1.0.0", "URL": "https://github.com/tristanlussier26-spec/maskapar"}
json.dump(manifest, open(os.path.join(PDIR, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

PLUGIN_JS = r"""
// maskapar : plugin Stream Deck <-> QLC+ (WebSocket sur le port 9999, QLC+ lancé avec -w)
const QLC='127.0.0.1:9999';
let sd=null, qlc=null, keys={}, values={}, names={}, queue=[], waiting=null, retry=null, poll=null, guard=null;
const send=o=>{try{sd&&sd.readyState===1&&sd.send(JSON.stringify(o))}catch(e){}};
const up=()=>qlc&&qlc.readyState===1;
// On retrouve le widget par son NOM dans QLC+ (getWidgetsList) : les numéros peuvent changer, pas les noms.
const idOf=s=>(s.name&&names[s.name])||s.id;
function active(s){ const v=values[idOf(s)]; const mode=s.mode||'bouton';
  return mode==='valeur' ? v!==undefined && Number(v)===Number(s.value) : Number(v)>0; }
// ---------------- dessin des touches ----------------
const lum=c=>{const n=parseInt(c.slice(1),16);return .299*(n>>16)+.587*((n>>8)&255)+.114*(n&255)};
const mix=(c,t,a)=>{const x=parseInt(c.slice(1),16),y=parseInt(t.slice(1),16),f=s=>Math.round(((x>>s)&255)*(1-a)+((y>>s)&255)*a);
  return '#'+((1<<24)|(f(16)<<16)|(f(8)<<8)|f(0)).toString(16).slice(1)};
const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function iconSVG(n,ic,lv){
  const S='fill="none" stroke="'+ic+'" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"', F='fill="'+ic+'"';
  switch(n){
  case 'dot': return '<circle cx="24" cy="24" r="19" '+F+'/>';
  case 'chase': return '<path d="M4 8L20 24L4 40ZM22 8L38 24L22 40Z" '+F+'/><path d="M40 8L46 24L40 40Z" '+F+' opacity=".55"/>';
  case 'wave': return '<path d="M2 24Q8 4 14 24T26 24T38 24T48 24" '+S+'/>';
  case 'alt': return '<circle cx="12" cy="24" r="9" '+F+'/><circle cx="36" cy="24" r="9" fill="none" stroke="'+ic+'" stroke-width="4"/>';
  case 'rainbow': return ['#ff3b30','#ff9f0a','#32d74b','#0a84ff'].map((c,i)=>'<path d="M'+(4+i*4)+' 40A'+(20-i*4)+' '+(20-i*4)+' 0 0 1 '+(44-i*4)+' 40" fill="none" stroke="'+c+'" stroke-width="4"/>').join('');
  case 'breath': return '<circle cx="24" cy="24" r="7" '+F+'/><circle cx="24" cy="24" r="14" fill="none" stroke="'+ic+'" stroke-width="3.5" opacity=".7"/><circle cx="24" cy="24" r="21" fill="none" stroke="'+ic+'" stroke-width="3" opacity=".4"/>';
  case 'police': return '<path d="M10 36V26A14 14 0 0 1 24 12V36Z" fill="#ff3b30"/><path d="M38 36V26A14 14 0 0 0 24 12V36Z" fill="#0a84ff"/><rect x="6" y="38" width="36" height="6" rx="3" '+F+'/><path d="M24 2V7M8 8L11 12M40 8L37 12" '+S.replace('stroke-width="5"','stroke-width="3"')+'/>';
  case 'spark': return '<path d="M22 2L27 18L43 23L27 28L22 44L17 28L1 23L17 18Z" '+F+'/><path d="M39 3L41 8L46 10L41 12L39 17L37 12L32 10L37 8Z" '+F+' opacity=".7"/>';
  case 'strobe': return '<path d="M29 1L9 27H22L18 47L39 20H26Z" '+F+'/>';
  case 'stop': return '<rect x="8" y="8" width="32" height="32" rx="6" '+F+'/>';
  case 'power': return '<path d="M24 4V23" '+S+'/><path d="M14 11A18 18 0 1 0 34 11" '+S+'/>';
  case 'house': return '<path d="M3 24L24 5L45 24H38V42H10V24Z" '+F+'/>';
  case 'people': return '<circle cx="15" cy="13" r="7" '+F+'/><path d="M2 42Q2 24 15 24Q28 24 28 42Z" '+F+'/><circle cx="35" cy="15" r="6" '+F+' opacity=".75"/><path d="M24 42Q24 27 35 27Q46 27 46 42Z" '+F+' opacity=".75"/>';
  case 'spot': return '<path d="M12 28L36 28L47 46L1 46Z" '+F+' opacity=".5"/><path d="M15 4H33L37 20H11Z" '+F+'/><rect x="20" y="20" width="8" height="6" '+F+'/>';
  case 'level': { const n=Math.round(5*Math.max(0,Math.min(1,lv))); let o='';
    for(let i=0;i<5;i++) o+='<rect x="'+(3+i*9)+'" y="'+(40-(8+i*7))+'" width="7" height="'+(8+i*7)+'" rx="2" '+F+(i<n?'':' opacity=".25"')+'/>'; return o; }
  default: return '<circle cx="24" cy="24" r="19" '+F+'/>';
  }
}
function faceSVG(s,on,online){
  const col=/^#[0-9a-f]{6}$/i.test(s.color||'')?s.color:'#3a4150', light=lum(col)>150;
  const top=on?mix(col,'#ffffff',.2):'#252c38', bot=on?mix(col,'#000000',.3):'#11151c';
  const ic=on?(light?'#10141a':'#ffffff'):mix(col,'#ffffff',.12), tx=on?(light?'#10141a':'#ffffff'):'#b4bdca';
  const lines=String(s.label||s.name||'').split('\n').slice(0,2), two=lines.length>1;
  const fs=Math.max(...lines.map(l=>l.length))>9?17:(two?20:22);
  const txt=lines.map((l,i)=>'<text x="72" y="'+(two?(104+i*24):124)+'" font-size="'+fs+'" font-weight="700" text-anchor="middle" fill="'+tx+'" font-family="Segoe UI,Arial,sans-serif">'+esc(l)+'</text>').join('');
  const gid='g'+col.slice(1)+(on?'1':'0');   // id unique : plusieurs touches peuvent se retrouver dans le même document
  return '<svg xmlns="http://www.w3.org/2000/svg" width="144" height="144" viewBox="0 0 144 144" data-on="'+(on?1:0)+'" data-offline="'+(online?0:1)+'">'
   +'<defs><linearGradient id="'+gid+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+top+'"/><stop offset="1" stop-color="'+bot+'"/></linearGradient></defs>'
   +'<rect width="144" height="144" fill="#000"/><rect x="5" y="5" width="134" height="134" rx="24" fill="url(#'+gid+')"/>'
   +(on?'<rect x="5" y="5" width="134" height="134" rx="24" fill="none" stroke="#fff" stroke-opacity=".92" stroke-width="4"/>'
       :'<rect x="5" y="5" width="134" height="134" rx="24" fill="none" stroke="'+col+'" stroke-opacity=".5" stroke-width="3"/><rect x="38" y="5" width="68" height="6" rx="3" fill="'+col+'"/>')
   +'<g transform="translate('+(two?38:36)+','+(two?12:16)+') scale('+(two?1.4:1.5)+')">'+iconSVG(s.icon,ic,s.lv!=null?s.lv:(Number(s.value)||0)/255)+'</g>'+txt
   +(online?'':'<circle cx="124" cy="20" r="11" fill="#e8251a"/><rect x="118" y="18" width="12" height="4" fill="#fff"/>')+'</svg>';
}
function face(ctx){
  const k=keys[ctx]; if(!k||!k.settings) return; const s=k.settings;
  send({event:'setImage',context:ctx,payload:{image:'data:image/svg+xml;charset=utf8,'+encodeURIComponent(faceSVG(s,up()&&active(s),up())),target:0}});
}
const faces=()=>Object.keys(keys).forEach(face);
// ---------------- connexion à QLC+ ----------------
function sync(){ const ids=new Set(Object.values(keys).map(k=>k.settings&&idOf(k.settings)).filter(Boolean));
  ids.forEach(i=>{ if(!queue.includes(i)) queue.push(i); }); pump(); }
function pump(){ if(waiting!==null||!queue.length||!up()) return; waiting=queue.shift();
  qlc.send('QLC+API|getWidgetStatus|'+waiting); clearTimeout(guard); guard=setTimeout(()=>{waiting=null;pump();},1200); }
function connectQLC(){
  clearTimeout(retry); clearInterval(poll); queue=[]; waiting=null;
  // une requête HTTP à la page web active les messages « ID|BUTTON|etat » poussés par QLC+
  let go=false; const open=()=>{ if(go) return; go=true;
    try{ qlc=new WebSocket('ws://'+QLC+'/qlcplusWS'); }catch(e){ retry=setTimeout(connectQLC,3000); return; }
    qlc.onopen=()=>{ values={}; qlc.send('QLC+API|getWidgetsList'); faces(); sync(); poll=setInterval(sync,3000); };
    qlc.onclose=()=>{ clearInterval(poll); faces(); retry=setTimeout(connectQLC,3000); };
    qlc.onerror=()=>{};
    qlc.onmessage=e=>{ const t=String(e.data); let m;
      if((m=t.match(/^(\d+)\|(?:BUTTON|SLIDER)\|(\d+)/))){ values[m[1]]=Number(m[2]); faces(); return; }
      if(t.indexOf('QLC+API|getWidgetsList|')===0){ const p=t.split('|').slice(2); names={}; for(let i=0;i+1<p.length;i+=2) if(p[i+1]&&!(p[i+1] in names)) names[p[i+1]]=p[i]; faces(); sync(); return; }
      if(t.indexOf('QLC+API|getWidgetStatus|')===0){ if(waiting!==null){ values[waiting]=Number(t.split('|')[2])||0; waiting=null; faces(); } clearTimeout(guard); pump(); } };
  };
  try{ fetch('http://'+QLC+'/',{mode:'no-cors',cache:'no-store'}).then(open,open); }catch(e){ open(); }
  setTimeout(open,2500);
}
const qsend=(msg,ctx)=>{ if(up()){ qlc.send(msg); return true; } send({event:'showAlert',context:ctx}); return false; };
const press=(id,ctx)=>{ if(qsend(id+'|255',ctx)) qlc.send(id+'|0'); };
function connectElgatoStreamDeckSocket(port,pluginUUID,registerEvent,info){
  sd=new WebSocket('ws://127.0.0.1:'+port);
  sd.onopen=()=>{ send({event:registerEvent,uuid:pluginUUID}); connectQLC(); };
  sd.onmessage=e=>{ const m=JSON.parse(e.data), c=m.context, s=(m.payload&&m.payload.settings)||{};
    switch(m.event){
      case 'willAppear': case 'didReceiveSettings': keys[c]={settings:s}; face(c); sync(); break;
      case 'willDisappear': delete keys[c]; break;
      case 'keyDown': { const mode=s.mode||'bouton', id=idOf(s);
        if(!id){ send({event:'showAlert',context:c}); break; }
        if(mode==='valeur'){ if(qsend(id+'|'+(s.value||0),c)){ values[id]=Number(s.value||0); faces(); } }
        else if(mode==='maintenir') press(id,c);          // tenir : allume à l'appui...
        else qsend(id+'|255',c);
        break; }
      case 'keyUp': { const mode=s.mode||'bouton', id=idOf(s);
        if(!id) break;
        if(mode==='maintenir') press(id,c);               // ...et éteint au relâchement
        else if(mode==='bouton') qsend(id+'|0',c);
        break; }
    } };
}
"""
open(os.path.join(PDIR, "plugin.html"), "w", encoding="utf-8").write(
    "<!DOCTYPE html><html><head><meta charset='utf-8'><title>maskapar</title></head><body><script>" + PLUGIN_JS + "</script></body></html>")

WLIST = json.dumps([{"id": i, "type": t, "name": n} for n, (i, t) in sorted(W.items(), key=lambda x: x[1][0])], ensure_ascii=False)
PI = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>maskapar</title><style>
body{background:#2d2d2d;color:#d8d8d8;font:13px system-ui,sans-serif;margin:0;padding:10px}
label{display:block;margin:10px 0 4px;color:#9aa1ab}select,input{width:100%;box-sizing:border-box;background:#3d3d3d;color:#fff;border:1px solid #555;border-radius:4px;padding:6px;font:inherit}
.row{display:flex;gap:8px}.row>*{flex:1}small{color:#9aa1ab;display:block;margin-top:10px;line-height:1.4}
</style></head><body>
<label for="w">Widget QLC+</label><select id="w"></select>
<div class="row"><div><label for="m">Action</label><select id="m"><option value="bouton">Appuyer (bouton)</option><option value="valeur">Mettre une valeur (slider)</option><option value="maintenir">Tenir (allumé tant qu'on appuie)</option></select></div>
<div><label for="v">Valeur 0-255</label><input id="v" type="number" min="0" max="255" value="255"></div></div>
<div class="row"><div><label for="c">Couleur</label><input id="c" type="color" value="#333a44"></div>
<div><label for="i">Icône</label><select id="i"><option value="dot">Pastille</option><option value="chase">Chase</option><option value="wave">Vague</option><option value="alt">Alterne</option><option value="rainbow">Arc-en-ciel</option><option value="breath">Respiration</option><option value="police">Police</option><option value="spark">Étincelles</option><option value="strobe">Éclair</option><option value="stop">Stop</option><option value="power">Power</option><option value="house">Salle</option><option value="people">Public</option><option value="spot">Projecteur</option><option value="level">Niveau</option></select></div></div>
<label for="t">Texte (utilise / pour un retour à la ligne)</label><input id="t" type="text" maxlength="24">
<small>QLC+ doit être ouvert avec l'accès web (-w), WebSocket sur le port 9999. Point rouge sur la touche = QLC+ pas joint.<br>Le slider FOH est bloqué à 70 % (178) dans QLC+.</small>
<script>
const W=__WLIST__; let sd,ctx,st={};
const $=id=>document.getElementById(id);
$('w').innerHTML='<option value="">— choisir —</option>'+W.map(w=>`<option value="${w.id}">${w.id} · ${w.type} · ${w.name.replace(/</g,'&lt;')}</option>`).join('');
function save(){ const w=W.find(x=>String(x.id)===$('w').value);
  st={id:$('w').value,mode:$('m').value,value:Math.max(0,Math.min(255,parseInt($('v').value)||0)),color:$('c').value,name:w?w.name:'',icon:$('i').value,label:($('t').value||(w?w.name:'')).split('/').map(x=>x.trim()).join('\n'),lv:Math.max(0,Math.min(1,(parseInt($('v').value)||0)/255))};
  if(w&&w.type==='Slider'&&st.mode==='bouton'){ st.mode='valeur'; $('m').value='valeur'; }
  sd.send(JSON.stringify({event:'setSettings',context:ctx,payload:st})); }
['w','m','v','c','i','t'].forEach(i=>$(i).addEventListener('change',save));
function connectElgatoStreamDeckSocket(port,uuid,reg,info,act){
  ctx=uuid; const a=JSON.parse(act||'{}'); st=(a.payload&&a.payload.settings)||{};
  if(st.id) $('w').value=st.id; if(st.mode) $('m').value=st.mode; if(st.value!=null) $('v').value=st.value; if(st.color) $('c').value=st.color; if(st.icon) $('i').value=st.icon; if(st.label) $('t').value=String(st.label).split('\n').join(' / ');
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

# ---- profil XL (8 colonnes x 4 rangées)
acts = {}
for r, row in enumerate(layout):
    for c, (wname, mode, val, label, col, ico, lv) in enumerate(row):
        wid = W[wname][0]
        acts["%d,%d" % (c, r)] = {"Name": "Bouton QLC+", "UUID": ACTION, "State": 0,
            "Settings": {"id": str(wid), "mode": mode, "value": val, "color": col, "name": wname, "label": label, "icon": ico, "lv": lv},
            "States": [{"Title": "", "ShowTitle": False}]}   # le nom est dessiné dans l'image de la touche
prof = {"Actions": acts, "DeviceModel": "20GAT9901", "DeviceUUID": "", "Name": "maskapar", "Version": "1.0"}
pid = str(uuid.uuid5(uuid.NAMESPACE_URL, "maskapar-xl")).upper()
tmp = os.path.join(SD, "_profile", pid + ".sdProfile"); os.makedirs(tmp)
json.dump(prof, open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.makedirs(os.path.join(PDIR, "profiles"))
zipdir(tmp, os.path.join(PDIR, "profiles", "maskapar-XL.streamDeckProfile"), pid + ".sdProfile")   # livré DANS le plugin (manifest > Profiles)
shutil.copy(os.path.join(PDIR, "profiles", "maskapar-XL.streamDeckProfile"), os.path.join(SD, "maskapar-XL.streamDeckProfile"))
shutil.rmtree(os.path.join(SD, "_profile"))
zipdir(PDIR, os.path.join(SD, "maskapar.streamDeckPlugin"), PLUG + ".sdPlugin")
print("OK :", len(acts), "touches,", len(W), "widgets")
