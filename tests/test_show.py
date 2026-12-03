"""Test d'intégration : QLC+ doit tourner avec  qlcplus -w -o show/Show-PAR.qxw
Pilote les widgets par la WebSocket (comme le Stream Deck) et lit les valeurs DMX.
Usage : python tests/test_show.py        (pip install websockets)"""
import asyncio, sys, re, os
import websockets

URL = "ws://127.0.0.1:9999/qlcplusWS"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDS = {}
for line in open(os.path.join(ROOT, "docs", "streamdeck-ids.md"), encoding="utf-8"):
    m = re.match(r"\| (\d+) \| (\w+) \| (.+) \|", line)
    if m: IDS[m.group(3)] = int(m.group(1))

MOS = [1, 11, 21, 41, 51, 61]          # PAR de scène, colonnes, mezzanine (adresses DMX 1-based)
PUB = 131                              # MOSFiATA vers le public
UK = [81, 91]
FOH = [121, 122, 123]
ABSENT = [31, 71]                      # retirés : doivent rester à 0 en tout temps
fails, passes = [], 0

def check(name, cond, info=""):
    global passes
    if cond: passes += 1; print("  ok   ", name)
    else: fails.append(name); print("  ECHEC", name, info)

class Q:
    def __init__(s, ws): s.ws = ws
    async def raw(s, msg, w=1.5):
        await s.ws.send(msg)
        try: return await asyncio.wait_for(s.ws.recv(), w)
        except Exception: return None
    async def dmx(s):
        r = await s.raw("QLC+API|getChannelsValues|1|1|200")
        p = r.split("|")[2:]
        return {int(p[i]): int(p[i + 1]) for i in range(0, len(p) - 2, 3)}
    async def press(s, name):
        await s.ws.send("%d|255" % IDS[name]); await s.ws.send("%d|0" % IDS[name]); await asyncio.sleep(0.5)
    async def down(s, name): await s.ws.send("%d|255" % IDS[name]); await asyncio.sleep(0.5)
    async def up(s, name): await s.ws.send("%d|0" % IDS[name]); await asyncio.sleep(0.5)
    async def slider(s, name, v): await s.ws.send("%d|%d" % (IDS[name], v)); await asyncio.sleep(0.5)

async def main():
    async with websockets.connect(URL, ping_interval=None, close_timeout=1) as ws:
        q = Q(ws)
        # ---- état de départ
        d = await q.dmx(); check("départ : tout à 0", all(v == 0 for v in d.values()), {k: v for k, v in d.items() if v})

        # ---- slider MOSFiATA : dimmer = canal +0, seulement aux adresses en place
        await q.slider("MOSFiATA", 255); d = await q.dmx()
        check("slider MOSFiATA -> dimmers 255 aux 6 PAR de scène", all(d[a] == 255 for a in MOS), [(a, d[a]) for a in MOS])
        check("slider MOSFiATA ne touche pas 131 / U`King", d[PUB] == 0 and all(d[a] == 0 for a in UK))
        check("adresses retirées (31, 71) restent à 0", all(d[a + i] == 0 for a in ABSENT for i in range(7)))
        await q.slider("MOSFiATA", 0)

        # ---- couleurs : solo (une seule à la fois), sur R/G/B = +1/+2/+3
        await q.slider("MOSFiATA", 255)
        for nom, rgb in [("Rouge", (255, 0, 0)), ("Vert", (0, 255, 0)), ("Bleu", (0, 0, 255)), ("Ambre", (255, 110, 0)), ("Blanc", (255, 255, 255))]:
            await q.press(nom); d = await q.dmx()
            ok = all((d[a + 1], d[a + 2], d[a + 3]) == rgb for a in MOS)
            check("couleur %s = %s partout (solo)" % (nom, rgb), ok, [(a, d[a + 1], d[a + 2], d[a + 3]) for a in MOS])
        check("couleurs : 131 (public) et retirés non touchés", d[PUB + 1] == 0 and all(d[a + 1] == 0 for a in ABSENT))
        await q.press("Blanc")  # toggle off
        d = await q.dmx(); check("re-appuyer = éteint (toggle)", all(d[a + 1] == 0 for a in MOS), [d[a + 1] for a in MOS])
        await q.slider("MOSFiATA", 0)

        # ---- scène mixte
        await q.slider("MOSFiATA", 255); await q.press("Scène blanc Côté rouge"); d = await q.dmx()
        check("blanc devant / rouge côté", (d[1 + 1], d[1 + 2]) == (255, 255) and (d[41 + 1], d[41 + 2]) == (255, 0), (d[2], d[3], d[42], d[43]))
        await q.press("Scène blanc Côté rouge"); await q.slider("MOSFiATA", 0)

        # ---- salle (U`King): RGBW = +1..+4
        await q.slider("Salle", 255); await q.press("Salle chaud"); d = await q.dmx()
        check("Salle chaud : R,G,B,W corrects", all((d[a + 1], d[a + 2], d[a + 3], d[a + 4]) == (255, 120, 20, 180) for a in UK), [(d[a + 1], d[a + 2], d[a + 3], d[a + 4]) for a in UK])
        await q.press("Salle chaud"); await q.slider("Salle", 0)

        # ---- FOH : jamais plus de 178 (70 %)
        mx = 0
        for v in (50, 100, 178, 200, 255):
            await q.slider("FOH max 70%", v); d = await q.dmx(); mx = max(mx, max(d[a] for a in FOH))
            print("       slider FOH envoyé %3d -> DMX %s" % (v, [d[a] for a in FOH]))
        check("slider FOH : jamais > 178 (70 %)", mx <= 178, mx)
        await q.slider("FOH max 70%", 0)
        for nom, att in [("FOH 35 %", 89), ("FOH 50 %", 127), ("FOH 70 %", 178)]:
            await q.press(nom); d = await q.dmx()
            check("preset %s = %d sur les 3 lekos" % (nom, att), all(d[a] == att for a in FOH), [d[a] for a in FOH]); await q.press(nom)
        check("lekos : canal 124 libre toujours à 0", (await q.dmx())[124] == 0)

        # ---- strobe logiciel : le dimmer alterne vite, et s'arrête net (rien de collé)
        await q.press("STROBE"); seen = set()
        for _ in range(30):
            d = await q.dmx(); seen.add((d[1], d[2], d[3], d[PUB])); await asyncio.sleep(0.03)
        check("STROBE : alterne allumé blanc / éteint", (255, 255, 255, 255) in seen and (0, 0, 0, 0) in seen, sorted(seen)[:4])
        await q.press("STROBE"); await asyncio.sleep(0.3); d = await q.dmx()
        check("STROBE coupé : tout à 0, rien de collé", all(v == 0 for v in d.values()), {k: v for k, v in d.items() if v})
        await q.slider("MOSFiATA", 255); await q.press("Rouge")
        await q.press("STROBE"); await asyncio.sleep(0.4); await q.press("STROBE"); await asyncio.sleep(0.3); d = await q.dmx()
        check("STROBE puis arrêt pendant qu'une couleur joue : retour exact au rouge fixe", all((d[a], d[a + 1], d[a + 2], d[a + 3], d[a + 4]) == (255, 255, 0, 0, 0) for a in MOS), [(a, d[a], d[a + 1], d[a + 4]) for a in MOS])
        await q.press("Rouge"); await q.slider("MOSFiATA", 0)

        # ---- aucun canal LTP (strobe) ne reste collé après une couleur
        await q.slider("MOSFiATA", 255); await q.press("Bleu"); d = await q.dmx()
        check("couleur : canaux strobe/fonction/vitesse à 0", all(d[a + i] == 0 for a in MOS for i in (4, 5, 6)), [(a, d[a + 4], d[a + 5], d[a + 6]) for a in MOS])
        await q.press("Bleu"); await q.slider("MOSFiATA", 0)
        await q.slider("Salle", 255); await q.press("Salle bleu"); d = await q.dmx()
        check("Salle bleu : strobe U`King à 0", all(d[a + 5] == 0 for a in UK)); await q.press("Salle bleu"); await q.slider("Salle", 0)

        # ---- public
        await q.press("Public flash"); d = await q.dmx()
        check("Public flash : 131 blanc", (d[PUB], d[PUB + 1], d[PUB + 2], d[PUB + 3]) == (255, 255, 255, 255))
        await q.press("Public flash")

        # ---- chases / effets : on échantillonne
        async def sample(nom, n=14, dt=0.12, addrs=None):
            await q.press(nom); seq = []
            for _ in range(n):
                d = await q.dmx(); seq.append(d); await asyncio.sleep(dt)
            await q.press(nom); await asyncio.sleep(0.4)
            return seq
        seq = await sample("Scène G>D", 20, 0.1)
        act = {tuple(a for a in (1, 11, 21) if s[a] > 0) for s in seq}
        check("chase Scène G>D : allume 1, puis 11, puis 21", {(1,), (11,), (21,)} <= act, act)
        seq = await sample("Alterne", 20, 0.1)
        act = {tuple(a for a in (1, 11, 21) if s[a] > 0) for s in seq}
        check("chase Alterne : (1,21) puis (11)", {(1, 21), (11,)} <= act, act)
        seq = await sample("Vague", 24, 0.1)
        act = {tuple(a for a in (1, 11, 21, 41, 51, 61) if s[a] > 0) for s in seq}
        check("chase Vague : scène, puis colonne/mezz avant, puis fond", {(1, 11, 21), (41, 61), (51,)} <= act, act)
        seq = await sample("Arc-en-ciel", 40, 0.15)
        cols = {(s[1 + 1], s[1 + 2], s[1 + 3]) for s in seq}
        check("effet Arc-en-ciel : au moins 3 couleurs différentes", len(cols) >= 3, sorted(cols)[:6])
        seq = await sample("Respiration", 45, 0.1)
        dv = [s[1] for s in seq]
        check("effet Respiration : l'intensité varie (fondu)", max(dv) - min(dv) >= 100 and len(set(dv)) > 4, dv)
        seq = await sample("Police", 12, 0.1)
        cols = {(s[2], s[4]) for s in seq}
        check("effet Police : rouge/bleu alternés", len(cols) >= 2, cols)
        seq = await sample("Pétillant", 25, 0.1)
        act = {a for s in seq for a in MOS if s[a] > 0}
        check("effet Pétillant : plusieurs PAR s'allument au hasard", len(act) >= 3, act)

        # ---- STOP TOUT : arrête chases, effets et couleurs en même temps
        await q.slider("MOSFiATA", 255); await q.press("Rouge"); await q.press("Vague"); await q.press("Arc-en-ciel"); await q.press("Salle lente")
        d = await q.dmx(); check("avant STOP TOUT : ça joue", any(d[a] > 0 for a in MOS))
        await q.slider("MOSFiATA", 0); await q.press("STOP TOUT"); await asyncio.sleep(4.0); d = await q.dmx()   # « Salle lente » fond en 3 s
        check("STOP TOUT : tout retombe à 0 (chase + effet + couleur)", all(v == 0 for v in d.values()), {k: v for k, v in d.items() if v})
        await q.press("Scène G>D"); await q.press("Stop chase"); await asyncio.sleep(0.6); d = await q.dmx()
        check("Stop chase : arrête le chase", all(d[a] == 0 for a in MOS), [d[a] for a in MOS]); await q.press("Stop chase")
        # blackout : bouton d'action QLC+ (coupe la sortie), rappuyer = rétablit
        await q.slider("MOSFiATA", 255); await q.press("Rouge"); await asyncio.sleep(0.3)
        await q.press("BLACKOUT"); await asyncio.sleep(0.5); d = await q.dmx()
        print("       pendant BLACKOUT (lecture API) :", [d[a] for a in MOS[:3]], "(l'API lit parfois avant le noir)")
        st = await q.raw("QLC+API|getWidgetStatus|%d" % IDS["BLACKOUT"]); print("       statut BLACKOUT :", st)
        check("BLACKOUT : le bouton passe à actif", st is not None and st.endswith("|255"), st)
        await q.press("BLACKOUT"); await asyncio.sleep(0.4)
        st = await q.raw("QLC+API|getWidgetStatus|%d" % IDS["BLACKOUT"])
        check("BLACKOUT rappuyé : le bouton revient inactif", st is not None and st.endswith("|0"), st)
        await q.press("STOP TOUT"); await q.slider("MOSFiATA", 0)

        # ---- tout est revenu à 0 ?
        await asyncio.sleep(0.5); d = await q.dmx()
        check("fin : tout retombe à 0", all(v == 0 for v in d.values()), {k: v for k, v in d.items() if v})

asyncio.run(main())
print("\n%d tests ok, %d échecs" % (passes, len(fails)))
for f in fails: print("  -", f)
sys.exit(1 if fails else 0)
