"""Génère docs/Plan-adressage-DMX.pdf (pip install reportlab).
Usage : python scripts/pdf.py"""
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white, black
W,H=letter
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
c=canvas.Canvas(os.path.join(ROOT,"docs","Plan-adressage-DMX.pdf"),pagesize=letter)
c.setTitle("Plan d'adressage DMX - PAR")
GREEN=HexColor('#1e9e4a');PURP=HexColor('#8e44ad');GRAY=HexColor('#8a8f99');DARK=HexColor('#1d2129');ORANGE=HexColor('#ff5a36')
def T(y): return H-y
def zone(x,y,w,h,label,fill,stroke):
    c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke));c.setLineWidth(1.5)
    c.roundRect(x,T(y+h),w,h,8,fill=1,stroke=1)
    c.setFillColor(HexColor(stroke));c.setFont("Helvetica-Bold",11);c.drawCentredString(x+w/2,T(y+15),label)
def fix(x,y,col,name,addr,d):
    import math
    dx,dy={'down':(0,1),'up':(0,-1),'right':(1,0),'left':(-1,0)}[d]
    c.setStrokeColor(col);c.setLineWidth(2.5);c.line(x,T(y),x+dx*26,T(y+dy*26))
    tx,ty=x+dx*30,y+dy*30
    p=c.beginPath();
    if d=='down': p.moveTo(tx,T(ty));p.lineTo(tx-5,T(ty-8));p.lineTo(tx+5,T(ty-8))
    if d=='up': p.moveTo(tx,T(ty));p.lineTo(tx-5,T(ty+8));p.lineTo(tx+5,T(ty+8))
    if d=='right': p.moveTo(tx,T(ty));p.lineTo(tx-8,T(ty-5));p.lineTo(tx-8,T(ty+5))
    if d=='left': p.moveTo(tx,T(ty));p.lineTo(tx+8,T(ty-5));p.lineTo(tx+8,T(ty+5))
    p.close();c.setFillColor(col);c.drawPath(p,fill=1,stroke=0)
    c.circle(x,T(y),14,fill=1,stroke=0)
    c.setFillColor(white);c.setFont("Helvetica-Bold",10);c.drawCentredString(x,T(y+3.5),addr)
    c.setFillColor(DARK);c.setFont("Helvetica",8)
    lx,ly={'down':(x,y-19),'up':(x,y+24),'right':(x,y+24),'left':(x,y+24)}[d]
    c.drawCentredString(lx,T(ly),name)

# ---- page 1
c.setFillColor(DARK);c.setFont("Helvetica-Bold",18);c.drawString(50,T(50),"Plan d'adressage DMX - PAR")
c.setFont("Helvetica",10);c.setFillColor(GRAY);c.drawString(50,T(66),"Vu du plafond, scène en haut, gauche/droite vu du public. Rond = adresse DMX (fixes).")
zone(60,90,490,190,"SCÈNE",'#f3e3c7','#b98a3e')
zone(60,300,120,330,"MEZZANINE",'#e3f1e4','#4f9a5a')
zone(195,300,250,330,"PUBLIC",'#dde7f7','#6d8fc4')
zone(460,300,90,330,"COULOIR",'#eeeeee','#888888')
c.setFillColor(HexColor('#b98a3e'));c.setFont("Helvetica",8);c.drawCentredString(460,T(272),"bord de scène (côté public)")
for i,(x,a) in enumerate(zip([110,230,350],["1","11","21"])):
    fix(x,135,GREEN,"Scène %d"%(i+1),a,'down')
fix(305,240,GREEN,"Vers public","131",'down')
fix(105,390,GREEN,"Mezz avant","61",'right')
fix(205,375,GREEN,"Colonne avant","41",'right');fix(205,555,GREEN,"Colonne fond","51",'right')
fix(400,350,PURP,"Salle avant","81",'left');fix(400,585,PURP,"Salle fond","91",'left')
for x in (250,320,390): fix(x,490,DARK,"","",'up')
c.setFillColor(DARK);c.setFont("Helvetica",8);c.drawCentredString(320,T(515),"Lekos FOH - DMX-4 adr. 121 (ch. 121-123)")
# legend
y=660
for col,l in [(GREEN,"MOSFiATA 36 LED RGB - 7CH"),(PURP,"U`King 18x10W RGBW - 8CH"),(DARK,"Lekos (dimmer DMX-4)")]:
    c.setFillColor(col);c.circle(68,T(y-3),6,fill=1,stroke=0);c.setFillColor(DARK);c.setFont("Helvetica",10);c.drawString(82,T(y),l);y+=18
c.setFillColor(ORANGE);c.setFont("Helvetica-Bold",10);c.drawString(330,T(660),"Lekos FOH : jamais plus de 70 %")
c.setFillColor(DARK);c.setFont("Helvetica",9);c.drawString(330,T(675),"(limite à 178 dans QLC+)")
c.showPage()

# ---- page 2
c.setFillColor(DARK);c.setFont("Helvetica-Bold",16);c.drawString(50,T(50),"Liste d'adressage")
rows=[("Adr.","Fixture","Position","Mode","Canaux"),
("1","MOSFiATA","Scène 1 (gauche)","7CH","1-7"),("11","MOSFiATA","Scène 2","7CH","11-17"),
("21","MOSFiATA","Scène 3 (droite)","7CH","21-27"),
("41","MOSFiATA","Colonne avant","7CH","41-47"),("51","MOSFiATA","Colonne fond","7CH","51-57"),
("61","MOSFiATA","Mezzanine avant","7CH","61-67"),
("81","U`King","Salle avant (mur droit)","8CH","81-88"),("91","U`King","Salle fond (mur droit)","8CH","91-98"),
("121","DMX-4","Lekos FOH 1-2-3 (ch. 4 libre)","4 ch","121-124"),
("131","MOSFiATA","Vers le public","7CH","131-137")]
y=75;cw=[45,80,190,50,70]
for i,r in enumerate(rows):
    if i==0: c.setFillColor(DARK);c.rect(50,T(y+16),435,20,fill=1,stroke=0);c.setFillColor(white);c.setFont("Helvetica-Bold",10)
    else:
        if i%2==0: c.setFillColor(HexColor('#f1f2f5'));c.rect(50,T(y+16),435,20,fill=1,stroke=0)
        c.setFillColor(DARK);c.setFont("Helvetica",10)
    x=56
    for v,w in zip(r,cw): c.drawString(x,T(y+9),v);x+=w
    y+=20
c.setFont("Helvetica-Oblique",9);c.setFillColor(GRAY)
c.drawString(50,T(y+12),"Vérifie l'ordre des canaux dans le manuel : Dimmer, R, G, B, (Blanc), Strobe, Fonction, Vitesse.")

def dip(x,y,addr,title):
    c.setFillColor(DARK);c.setFont("Helvetica-Bold",12);c.drawString(x,T(y),title)
    on=[i for i in range(9) if addr>>i&1]
    for i in range(10):
        bx=x+i*24;by=y+12
        c.setFillColor(HexColor('#c0392b'));c.rect(bx,T(by+50),20,50,fill=1,stroke=0)
        is_on=i<9 and i in on
        c.setFillColor(white);c.rect(bx+4,T(by+(22 if is_on else 46)),12,18,fill=1,stroke=0)
        c.setFillColor(DARK);c.setFont("Helvetica-Bold",9);c.drawCentredString(bx+10,T(by+62),str(i+1))
        c.setFont("Helvetica",7);c.drawCentredString(bx+10,T(by+76),str(2**i) if i<9 else "mode")
    c.setFont("Helvetica",8);c.drawString(x+245,T(y+20),"ON (haut)");c.drawString(x+245,T(y+58),"OFF (bas)")
    c.setFont("Helvetica",10);c.drawString(x,T(y+104),"ON : "+", ".join(str(i+1) for i in on)+"   ("+" + ".join(str(2**i) for i in on)+" = %d)"%addr)
y+=40
c.setFillColor(DARK);c.setFont("Helvetica-Bold",12);c.drawString(50,T(y),"Régler l'adresse (MOSFiATA / U`King)")
y+=18;c.setFont("Helvetica",10)
for l in ["1. Appuie sur MODE (ou MENU) jusqu'à voir A001 (parfois d001).",
          "2. UP / DOWN jusqu'à l'adresse de la liste.","3. ENTER pour confirmer.",
          "4. Vérifie le mode : 7CH sur les MOSFiATA, 8CH sur les U`King.",
          "5. DMX-4 des lekos : adresse de départ 121."]:
    c.drawString(60,T(y),l);y+=15
c.save()
