"""Génère show/Show-PAR.qxw et les fixtures .qxf.
Pour enlever un PAR sans changer les adresses : ajoute son ID dans REMOVED.
Usage : python scripts/build.py"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,"fixtures")
SHOW=os.path.join(ROOT,"show")
AUTH="Tristan"
def qxf(manu, model, chans, modename, fname):
    x=['<?xml version="1.0" encoding="UTF-8"?>','<!DOCTYPE FixtureDefinition>',
       '<FixtureDefinition xmlns="http://www.qlcplus.org/FixtureDefinition">',
       ' <Creator>\n  <Name>Q Light Controller Plus</Name>\n  <Version>4.13.1</Version>\n  <Author>%s</Author>\n </Creator>'%AUTH,
       ' <Manufacturer>%s</Manufacturer>'%manu,' <Model>%s</Model>'%model,' <Type>Color Changer</Type>']
    for n,kind in chans:
        if kind=="dim":
            x.append(' <Channel Name="%s">\n  <Group Byte="0">Intensity</Group>\n  <Capability Min="0" Max="255">Intensité 0-100%%</Capability>\n </Channel>'%n)
        elif kind in("Red","Green","Blue","White"):
            x.append(' <Channel Name="%s">\n  <Group Byte="0">Intensity</Group>\n  <Colour>%s</Colour>\n  <Capability Min="0" Max="255">%s 0-100%%</Capability>\n </Channel>'%(n,kind,n))
        elif kind=="strobe":
            x.append(' <Channel Name="%s">\n  <Group Byte="0">Shutter</Group>\n  <Capability Min="0" Max="9">Pas de strobe</Capability>\n  <Capability Min="10" Max="255">Strobe lent à rapide</Capability>\n </Channel>'%n)
        elif kind=="func":
            x.append(' <Channel Name="%s">\n  <Group Byte="0">Effect</Group>\n  <Capability Min="0" Max="255">Mode / programmes internes (0 = manuel)</Capability>\n </Channel>'%n)
        elif kind=="speed":
            x.append(' <Channel Name="%s">\n  <Group Byte="0">Speed</Group>\n  <Capability Min="0" Max="255">Vitesse des programmes</Capability>\n </Channel>'%n)
    x.append(' <Mode Name="%s">'%modename)
    for i,(n,_) in enumerate(chans): x.append('  <Channel Number="%d">%s</Channel>'%(i,n))
    x.append(' </Mode>')
    x.append(' <Physical>\n  <Bulb Type="LED" Lumens="0" ColourTemperature="0"/>\n  <Dimensions Weight="1" Width="200" Height="200" Depth="150"/>\n  <Lens Name="Other" DegreesMin="25" DegreesMax="25"/>\n  <Focus Type="Fixed" PanMax="0" TiltMax="0"/>\n  <Technical PowerConsumption="50" DmxConnector="3-pin"/>\n </Physical>')
    x.append('</FixtureDefinition>\n')
    txt="\n".join(x)
    for d in (OUT,SHOW):   # aussi à côté du .qxw : QLC+ y retrouve les fixtures même si le dossier utilisateur est ailleurs
        os.makedirs(d,exist_ok=True)
        with open(os.path.join(d,fname),"w",encoding="utf-8") as fh: fh.write(txt)

MOS=[("Dimmer","dim"),("Rouge","Red"),("Vert","Green"),("Bleu","Blue"),("Strobe","strobe"),("Fonction","func"),("Vitesse","speed")]
UK=[("Dimmer","dim"),("Rouge","Red"),("Vert","Green"),("Bleu","Blue"),("Blanc","White"),("Strobe","strobe"),("Fonction","func"),("Vitesse","speed")]
qxf("MOSFiATA","PAR 36 LED RGB",MOS,"7 Channel","MOSFiATA-PAR-36-LED-RGB.qxf")
qxf("UKing","PAR 18x10W RGBW",UK,"8 Channel","UKing-PAR-18x10W-RGBW.qxf")

# ---- fixtures (address = 1-based DMX)
fx=[]  # (id,name,manu,model,mode,addr,nch)
mos_names=["Scène 1 (G)","Scène 2","Scène 3","Scène 4 (D)","Colonne avant","Colonne fond","Mezz avant","Mezz fond"]
for i,n in enumerate(mos_names):
    fx.append((i,n,"MOSFiATA","PAR 36 LED RGB","7 Channel",1+10*i,7))
fx.append((8,"Salle avant","UKing","PAR 18x10W RGBW","8 Channel",81,8))
fx.append((9,"Salle fond","UKing","PAR 18x10W RGBW","8 Channel",91,8))
fx.append((10,"Lekos FOH","Generic","Generic","3 Channel",121,3))
fx.append((11,"Vers public","MOSFiATA","PAR 36 LED RGB","7 Channel",131,7))
REMOVED={3,7}
fx=[f for f in fx if f[0] not in REMOVED]
MOSIDS=[i for i in range(8) if i not in REMOVED]; UKIDS=[8,9]; LEK=10

funcs=[]; fid=[0]
# Canal strobe de chaque fixture : c'est un canal LTP (il garde sa dernière valeur), donc chaque
# scène le remet à 0, sinon un PAR allumé après un STROBE continuerait de clignoter.
STROBE={**{i:4 for i in list(range(8))+[11]},8:5,9:5}
def scene(name, vals):  # vals: {fixture:{ch:val}}
    vals={f:dict(v) for f,v in vals.items() if f not in REMOVED}
    for f,v in vals.items():
        if f in STROBE: v.setdefault(STROBE[f],0)
    i=fid[0]; fid[0]+=1
    s=['  <Function ID="%d" Type="Scene" Name="%s">'%(i,name),'   <Speed FadeIn="0" FadeOut="0" Duration="0"/>']
    for f in sorted(vals):
        s.append('   <FixtureVal ID="%d">%s</FixtureVal>'%(f,",".join("%d,%d"%(c,v) for c,v in sorted(vals[f].items()))))
    s.append('  </Function>'); funcs.append("\n".join(s)); return i
def chaser(name, steps, hold=500, fade=0, order="Loop"):
    i=fid[0]; fid[0]+=1
    s=['  <Function ID="%d" Type="Chaser" Name="%s">'%(i,name),
       '   <Speed FadeIn="%d" FadeOut="%d" Duration="%d"/>'%(fade,fade,hold+fade),  # Duration = durée totale d'un pas (fondu + maintien)
       '   <Direction>Forward</Direction>','   <RunOrder>%s</RunOrder>'%order,
       '   <SpeedModes FadeIn="Common" FadeOut="Common" Duration="Common"/>']
    for n,st in enumerate(steps):
        s.append('   <Step Number="%d" FadeIn="0" Hold="0" FadeOut="0">%d</Step>'%(n,st))
    s.append('  </Function>'); funcs.append("\n".join(s)); return i

# couleurs scène (RGB seulement, dimmer géré par le slider)
colors={"Rouge":(255,0,0),"Vert":(0,255,0),"Bleu":(0,0,255),"Ambre":(255,110,0),"Magenta":(255,0,180),
        "Cyan":(0,220,255),"Blanc":(255,255,255),"Mauve":(130,0,255)}
colscenes=[]
for n,(r,g,b) in colors.items():
    colscenes.append((n,scene("Scène - "+n,{f:{1:r,2:g,3:b} for f in MOSIDS})))
# Front blanc + back couleur
fb=scene("Scène blanc / Côté rouge",{**{f:{1:255,2:255,3:255} for f in [0,1,2,3]},**{f:{1:255,2:0,3:0} for f in [4,5,6,7]}})
colscenes.append(("Scène blanc\nCôté rouge",fb))
# chase: dimmer par groupe
def dims(ids): return {f:{0:255} for f in ids}
tour=chaser("Chase - Scène G>D",[scene("_scene "+str(k),dims([k])) for k in range(4) if k not in REMOVED],hold=250)
vague=chaser("Chase - Vague vers le fond",[scene("_v1",dims([0,1,2,3])),scene("_v2",dims([4,6])),scene("_v3",dims([5,7]))],hold=400)
gd=chaser("Chase - Alterne scène",[scene("_impairs",dims([0,2])),scene("_pairs",dims([1,3]))],hold=300)
# ambiance salle
amb={"Salle chaud":(255,120,20,180),"Salle bleu":(0,40,255,0),"Salle blanc":(0,0,0,255),"Salle mauve":(140,0,255,0)}
ambsc=[(n,scene("Ambiance - "+n,{f:{0:255,1:r,2:g,3:b,4:w} for f in UKIDS})) for n,(r,g,b,w) in amb.items()]
blk=scene("Blackout PAR scène",{f:{0:0} for f in MOSIDS})
pubw=scene("Public - Flash blanc",{11:{0:255,1:255,2:255,3:255}})
pubc=[(n,scene("Public - "+n,{11:{0:255,1:r,2:g,3:b}})) for n,(r,g,b) in [("Rouge",(255,0,0)),("Bleu",(0,0,255)),("Ambre",(255,110,0))]]
# ---- effets
ALLMOS=MOSIDS+[11]
# Strobe LOGICIEL : le dimmer alterne vite entre 255 et 0 (HTP, donc il s'arrête net et ne laisse rien de collé,
# et il marche sans connaître le canal strobe du PAR). ~8 Hz.
sw_on=scene("_strobe on",{f:{0:255,1:255,2:255,3:255} for f in ALLMOS})
sw_off=scene("_strobe off",{f:{0:0} for f in ALLMOS})
fx_strobe=chaser("Effet - Strobe blanc",[sw_on,sw_off],hold=60)
cs=dict(colscenes)
fx_rainbow=chaser("Effet - Arc-en-ciel",[cs[n] for n in ["Rouge","Ambre","Vert","Cyan","Bleu","Magenta"]],hold=400,fade=800)
fx_breathe=chaser("Effet - Respiration",[scene("_resp haut",dims(MOSIDS)),scene("_resp bas",{f:{0:40} for f in MOSIDS})],hold=300,fade=1500)
L=[0,4,6]; Rr=[1,2,5]
def rgbd(ids,r,g,b): return {f:{0:255,1:r,2:g,3:b} for f in ids}
fx_police=chaser("Effet - Police",[scene("_police A",{**rgbd(L,255,0,0),**rgbd(Rr,0,0,255)}),scene("_police B",{**rgbd(L,0,0,255),**rgbd(Rr,255,0,0)})],hold=250)
fx_sparkle=chaser("Effet - Pétillant",[scene("_pet %d"%f,{f:{0:255,1:255,2:255,3:255}}) for f in MOSIDS],hold=120,order="Random")
fx_salle=chaser("Effet - Salle couleurs lentes",[f for _,f in ambsc],hold=2000,fade=3000)
foh=[(n,scene("FOH - "+n,{LEK:{0:v,1:v,2:v}})) for n,v in [("35 %",89),("50 %",127),("70 %",178)]]

# ---- XML
X=[]; A=X.append
A('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE Workspace>')
A('<Workspace xmlns="http://www.qlcplus.org/Workspace" CurrentWindow="VirtualConsole">')
A(' <Creator>\n  <Name>Q Light Controller Plus</Name>\n  <Version>4.13.1</Version>\n  <Author>%s</Author>\n </Creator>'%AUTH)
# Sortie déjà réglée (sinon QLC+ n'envoie rien) : câble USB-DMX (plugin « DMX USB », 1er appareil) ET Art-Net (vers le Pi).
# Testé sur un vrai QLC+ : deux sorties sur un même univers marchent ; une sortie sans appareil est ignorée.
A(' <Engine>\n  <InputOutputMap>\n   <Universe Name="Universe 1" ID="0" Passthrough="False">\n    <Output Plugin="DMX USB" Line="0"/>\n    <Output Plugin="ArtNet" Line="0"/>\n   </Universe>\n  </InputOutputMap>')
for i,n,m,mo,mode,addr,nch in fx:
    A('  <Fixture>\n   <Manufacturer>%s</Manufacturer>\n   <Model>%s</Model>\n   <Mode>%s</Mode>\n   <ID>%d</ID>\n   <Name>%s</Name>\n   <Universe>0</Universe>\n   <Address>%d</Address>\n   <Channels>%d</Channels>\n  </Fixture>'%(m,mo,mode,i,n,addr-1,nch))
def grp(gid,name,rows):  # rows: list of lists of fixture ids
    rows=[[f for f in r if f not in REMOVED] for r in rows]; rows=[r for r in rows if r]
    w=max(len(r) for r in rows)
    s=['  <FixtureGroup ID="%d">'%gid,'   <Name>%s</Name>'%name,'   <Size X="%d" Y="%d"/>'%(w,len(rows))]
    for y,r in enumerate(rows):
        for x,f in enumerate(r): s.append('   <Head X="%d" Y="%d" Fixture="%d">0</Head>'%(x,y,f))
    s.append('  </FixtureGroup>'); A("\n".join(s))
grp(0,"Plan MOSFiATA",[[0,1,2,3],[6,4],[7,5]])
grp(1,"Scène",[[0,1,2,3]]); grp(2,"Colonnes",[[4],[5]]); grp(3,"Mezzanine",[[6],[7]]); grp(4,"Côté gauche",[[6,4],[7,5]])
grp(5,"Salle (ambiance)",[[8],[9]])
grp(6,"Vers public",[[11]])
for f in funcs: A(f)
A(' </Engine>')

# ---- Virtual Console
wid=[0]
def nid(): wid[0]+=1; return wid[0]
# ---------- Virtual Console : thème sombre, boutons colorés, grille propre ----------
BW,BH,PX,PY=90,64,98,74      # taille d'un bouton et pas de la grille
HD=44                        # hauteur utile de l'en-tête d'un cadre (les boutons commencent en dessous)
FONT="Sans Serif,10,-1,5,75,0,0,0,0,0"    # gras
FONT_FRAME="Sans Serif,11,-1,5,75,0,0,0,0,0"
def qc(c):
    # QLC+ lit les couleurs de la Virtual Console comme un entier décimal 0xAARRGGBB (et non "#rrggbb", qui donne du noir)
    return c if c=="Default" else str(0xff000000|int(c[1:],16))
def lum(c): r,g,b=int(c[1:3],16),int(c[3:5],16),int(c[5:7],16); return 0.299*r+0.587*g+0.114*b
APP=('<Appearance>\n <FrameStyle>%s</FrameStyle>\n <ForegroundColor>%s</ForegroundColor>\n <BackgroundColor>%s</BackgroundColor>\n <BackgroundImage>None</BackgroundImage>\n <Font>%s</Font>\n</Appearance>')
WIDS=[]
def button(cap,f,x,y,w=BW,h=BH,bg="#3a4150",act="Toggle"):
    WIDS.append((wid[0]+1,"Bouton",cap.replace("\n"," ")))
    fn='<Function ID="%d"/>\n'%f if f is not None else ''
    fg="#111111" if lum(bg)>150 else "#ffffff"
    if act in("StopAll","Blackout"): cap=""     # QLC+ dessine son icône sur ces deux boutons : pas de texte par-dessus
    return ('<Button Caption="%s" ID="%d" Icon="">\n<WindowState Visible="False" X="%d" Y="%d" Width="%d" Height="%d"/>\n%s\n%s<Action>%s</Action>\n<Intensity Adjust="False">100</Intensity>\n</Button>'
            %(cap,nid(),x,y,w,h,APP%("Raised",qc(fg),qc(bg),FONT),fn,act))
def slider(cap,chans,x,y,hi=255,w=90,h=140,bg="#242a35"):
    WIDS.append((wid[0]+1,"Slider",cap))
    c="\n".join('  <Channel Fixture="%d">%d</Channel>'%(f,ch) for f,ch in chans)
    return ('<Slider Caption="%s" ID="%d" WidgetStyle="Slider" InvertedAppearance="false" CatchValues="true">\n<WindowState Visible="False" X="%d" Y="%d" Width="%d" Height="%d"/>\n%s\n<SliderMode ValueDisplayStyle="Exact" ClickAndGoType="None" Monitor="false">Level</SliderMode>\n<Level LowLimit="0" HighLimit="%d" Value="0">\n%s\n</Level>\n</Slider>'
            %(cap,nid(),x,y,w,h,APP%("Raised",qc("#ffffff"),qc(bg),FONT),hi,c))
def frame(tag,cap,x,y,w,h,children,bg="#1b2028"):
    return ('<%s Caption="%s" ID="%d">\n%s\n<AllowChildren>True</AllowChildren>\n<AllowResize>True</AllowResize>\n<ShowHeader>True</ShowHeader>\n<ShowEnableButton>False</ShowEnableButton>\n<WindowState Visible="False" X="%d" Y="%d" Width="%d" Height="%d"/>\n%s\n</%s>'
            %(tag,cap,nid(),APP%("Raised",qc("#e6e9ef"),qc(bg),FONT_FRAME),x,y,w,h,"\n".join(children),tag))
def fw(n): return n*PX+12                    # largeur d'un cadre pour n colonnes
def bx(k): return 8+(k%5)*PX                 # x du bouton k (5 colonnes max)
def by(k): return HD+(k//5)*PY
def btns(items): return [button(c,f,bx(k),by(k),bg=bg) for k,(c,f,bg) in enumerate(items)]

COL={"Rouge":"#e0201b","Vert":"#12b84a","Bleu":"#1e4fe0","Ambre":"#ff7a00","Magenta":"#ff1fb4","Cyan":"#12d6f2","Blanc":"#f2f2f2","Mauve":"#8a2be2"}
cb=[(n,f,COL.get(n,"#a33a3a")) for n,f in colscenes]
ambcol={"Salle chaud":"#d9731a","Salle bleu":"#1f5fd6","Salle blanc":"#d8d8d8","Salle mauve":"#8a3fd1"}
pubcol={"Rouge":"#d62828","Bleu":"#1f5fd6","Ambre":"#e08a00"}
vc=[]
# rangée 1
vc.append(frame("SoloFrame","Couleurs PAR scène",10,10,fw(5),198,btns(cb)))
vc.append(frame("Frame","Général",10+fw(5)+10,10,fw(2),198,[
    button("STROBE",fx_strobe,8,HD,w=2*PX-8,bg="#f4f4f4"),
    button("STOP TOUT",None,8,HD+PY,act="StopAll",bg="#c1121f"),
    button("BLACKOUT",None,8+PX,HD+PY,act="Blackout",bg="#0b0d11")]))
nx=10+fw(5)+10+fw(2)+10
vc.append(frame("Frame","Niveaux",nx,10,3*92+12,198,[
    slider("MOSFiATA",[(f,0) for f in MOSIDS],6,HD-6,w=90,h=152),
    slider("Salle",[(f,0) for f in UKIDS],6+92,HD-6,w=90,h=152),
    slider("FOH max 70%",[(LEK,c) for c in range(3)],6+184,HD-6,hi=178,w=90,h=152,bg="#3a2f12")]))
# rangée 2
Y2=218; H2=HD+PY+8
vc.append(frame("SoloFrame","Chases",10,Y2,fw(4),H2,btns([("Scène G>D",tour,"#2a6f97"),("Vague",vague,"#2a6f97"),("Alterne",gd,"#2a6f97"),("Stop chase",blk,"#4a5160")])))
vc.append(frame("SoloFrame","Effets",10+fw(4)+10,Y2,fw(5),H2,btns([("Arc-en-ciel",fx_rainbow,"#7b2cbf"),("Respiration",fx_breathe,"#1f9d8a"),("Police",fx_police,"#b5179e"),("Pétillant",fx_sparkle,"#e09f1f"),("Salle lente",fx_salle,"#4361ee")])))
# rangée 3
Y3=Y2+H2+10
vc.append(frame("SoloFrame","Ambiance salle",10,Y3,fw(4),H2,btns([(n,f,ambcol[n]) for n,f in ambsc])))
vc.append(frame("SoloFrame","PAR vers public",10+fw(4)+10,Y3,fw(4),H2,btns([("Public flash",pubw,"#f2f2f2")]+[("Public "+n.lower(),f,pubcol[n]) for n,f in pubc])))
vc.append(frame("SoloFrame","FOH lekos (max 70 %)",10+2*(fw(4)+10),Y3,fw(3),H2,btns([("FOH "+n,f,c) for (n,f),c in zip(foh,["#8a6d1a","#b08a1f","#d9a921"])])))
VCW=10+2*(fw(4)+10)+fw(3)+10; VCH=Y3+H2+10
with open(os.path.join(ROOT,"docs","streamdeck-ids.md"),"w",encoding="utf-8") as fh:
    fh.write("# IDs des widgets QLC+ pour le Stream Deck\n\nGénéré par scripts/build.py. Message WebSocket : `ID|255` (appui) puis `ID|0` (relâche). Slider : `ID|valeur` (0-255).\n\n| ID | Type | Nom |\n|---|---|---|\n")
    for i,t,n in WIDS: fh.write("| %d | %s | %s |\n"%(i,t,n))
A(' <VirtualConsole>\n<Frame Caption="">\n'+APP%("None","Default",qc("#11151b"),FONT)+"\n"+"\n".join(vc)+'\n</Frame>\n<Properties>\n <Size Width="%d" Height="%d"/>\n <GrandMaster ChannelMode="Intensity" ValueMode="Reduce" SliderMode="Normal"/>\n</Properties>\n </VirtualConsole>'%(VCW,VCH))
A(' <SimpleDesk>\n  <Engine/>\n </SimpleDesk>\n</Workspace>\n')
open(os.path.join(SHOW,"Show-PAR.qxw"),"w",encoding="utf-8").write("\n".join(X))
