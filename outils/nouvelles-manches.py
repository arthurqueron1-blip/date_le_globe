"""Ajoute des cartes dérivées et des manches à data.json et app.js.

Relançable : chaque carte dérivée est reconstruite à partir de sa carte de base,
les entités et manches ne sont ajoutées qu'une fois.

Usage : python3 -I outils/nouvelles-manches.py   (depuis la racine du dépôt)
Dépendance : shapely
"""
import json
import re
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.validation import make_valid

DATA, APP = 'data.json', 'app.js'
D = json.load(open(DATA, encoding='utf8'))
N, F, S, C, L = D['N'], D['F'], D['S'], D['C'], D['L']


def eid(name):
    return N.index(name)


def entity(en, fr, tr):
    """Renvoie l'id de l'entité, en la créant si besoin (avec ses traductions)."""
    if en in N:
        i = N.index(en)
    else:
        N.append(en)
        F.append(fr)
        i = len(N) - 1
    for lang, t in tr.items():
        L.setdefault(lang, {})[str(i)] = t
    return i


def geom(p):
    return make_valid(shape({'type': 'MultiPolygon', 'coordinates': p}))


def polys(g):
    """Géométrie shapely -> liste MultiPolygon, anneau extérieur horaire (convention d3)."""
    out = []
    parts = getattr(g, 'geoms', [g])
    for part in parts:
        if isinstance(part, Polygon):
            part = [part]
        elif isinstance(part, MultiPolygon):
            part = list(part.geoms)
        else:
            continue
        for pg in part:
            if pg.area < 1e-6:
                continue
            pg = orient(pg, sign=-1.0)
            m = mapping(pg)['coordinates']
            rings = []
            for ring in m:
                r = []
                for x, y in ring:
                    pt = [round(x, 3), round(y, 3)]
                    if not r or r[-1] != pt:
                        r.append(pt)
                if len(r) >= 4 and Polygon(r).area > 1e-7:
                    rings.append(r)
                elif not rings:
                    break  # anneau extérieur dégénéré : on abandonne ce polygone
            if rings:
                out.append(rings)
    return out


def carve(feats, area):
    """Retire `area` de toutes les entités d'une carte."""
    res = []
    for a, b, p in feats:
        g = geom(p)
        if g.intersects(area):
            g = g.difference(area)
            p = polys(g)
            if not p:
                continue
        res.append([a, b, p])
    return res


def snap_copy(src, dst):
    S[dst] = json.loads(json.dumps(S[src]))
    C[dst] = dict(C[src])


ROMAN_EMPIRE = eid('Roman Empire')
ROMAN_REP = eid('Roman Republic')
SELEUCID = eid('Seleucid Kingdom')
PARTHIA = eid('Parthia')
CASTILE = eid('Castile')
PORTUGAL = eid('Portugal')
HISPANIOLA = eid('Hispaniola (Spain)')
JAPAN_SENGOKU = eid('Japan (Warring States)')
TOKUGAWA = eid('Tokugawa shogunate')

ROMAN_GAUL = entity('Roman Gaul', 'Gaule romaine', {
    'zh': '罗马高卢', 'hi': 'रोमन गॉल', 'es': 'Galia romana', 'ar': 'بلاد الغال الرومانية',
    'bn': 'রোমান গল', 'pt': 'Gália romana', 'ru': 'Римская Галлия'})
GOA = entity('Portuguese Goa', 'Goa portugaise', {
    'zh': '葡属果阿', 'hi': 'पुर्तगाली गोवा', 'es': 'Goa portuguesa', 'ar': 'غوا البرتغالية',
    'bn': 'পর্তুগিজ গোয়া', 'pt': 'Goa portuguesa', 'ru': 'Португальский Гоа'})

# ---------- 52 av. J.-C. : après Alésia (base : 100 av. J.-C.) ----------
rome_1 = unary_union([geom(p) for a, b, p in S['-1'] if a == ROMAN_EMPIRE])
GAUL_BOX = Polygon([(-5.5, 48.5), (-2.0, 43.4), (3.2, 42.3), (7.6, 43.7), (7.0, 45.9), (6.0, 46.3),
                    (7.6, 47.6), (8.6, 47.7), (7.8, 49.0), (8.3, 49.6), (6.9, 51.0), (6.2, 51.9),
                    (4.0, 51.9), (1.5, 51.2), (-5.5, 48.5)])
# Pompée (66-63 av. J.-C.) : Bithynie, Pont occidental, Cilicie, Syrie
EAST_BOX = Polygon([(26.0, 42.5), (37.5, 42.0), (38.0, 37.5), (39.5, 36.5), (37.5, 33.0),
                    (35.5, 33.0), (34.8, 33.5), (35.8, 36.5), (32.0, 36.0), (26.0, 36.5)])
snap_copy('-100', '-52')
rep_100 = unary_union([geom(p) for a, b, p in S['-52'] if a == ROMAN_REP])
gaul = rome_1.intersection(GAUL_BOX)
east = rome_1.intersection(EAST_BOX).difference(rep_100)
feats = carve(S['-52'], unary_union([gaul, east]))
for f in feats:
    if f[0] == SELEUCID:  # royaume séleucide disparu en 63 av. J.-C. : Mésopotamie aux Parthes
        f[0] = f[1] = PARTHIA
feats.append([ROMAN_REP, ROMAN_REP, polys(east)])
feats.append([ROMAN_GAUL, ROMAN_REP, polys(gaul)])
S['-52'] = feats

# ---------- Hispaniola espagnole (1494 et correction de 1500) ----------
# seule l'île d'Hispaniola (Porto Rico n'est colonisée qu'en 1508)
hisp = unary_union([geom(p) for a, b, p in S['1530'] if a == HISPANIOLA]).intersection(
    Polygon([(-74.6, 17.4), (-68.2, 17.4), (-68.2, 20.2), (-74.6, 20.2)]))


def add_hispaniola(y):
    fs = [f for f in S[y] if f[0] != HISPANIOLA]
    fs = carve(fs, hisp)
    fs.append([HISPANIOLA, CASTILE, polys(hisp)])
    S[y] = fs


add_hispaniola('1500')
snap_copy('1500', '1494')

# ---------- 1510 : Goa portugaise (base : 1500) ----------
GOA_ISLANDS = Polygon([(73.80, 15.44), (73.88, 15.40), (73.96, 15.41), (74.00, 15.47),
                       (73.95, 15.52), (73.86, 15.53), (73.79, 15.50), (73.80, 15.44)])
snap_copy('1500', '1510')
S['1510'] = carve(S['1510'], GOA_ISLANDS) + [[GOA, PORTUGAL, polys(GOA_ISLANDS)]]

# ---------- Comptoirs portugais minuscules, absents des cartes d'origine ----------
MACAO = entity('Portuguese Macau', 'Macao portugais', {
    'zh': '葡属澳门', 'hi': 'पुर्तगाली मकाऊ', 'es': 'Macao portugués', 'ar': 'ماكاو البرتغالية',
    'bn': 'পর্তুগিজ ম্যাকাও', 'pt': 'Macau português', 'ru': 'Португальский Макао'})
MACAO_POLY = Polygon([(113.528, 22.180), (113.560, 22.180), (113.565, 22.200), (113.555, 22.218),
                      (113.535, 22.215), (113.528, 22.180)])
# 1543 : Bardez et Salcete s'ajoutent aux îles (Velhas Conquistas)
GOA_OLD = Polygon([(73.70, 15.72), (73.87, 15.78), (73.98, 15.60), (74.02, 15.45), (74.05, 15.20),
                   (73.95, 15.12), (73.88, 15.20), (73.78, 15.45), (73.70, 15.72)])
# fin XVIIIe : Novas Conquistas, territoire actuel de Goa
GOA_FULL = Polygon([(73.68, 15.72), (73.87, 15.80), (74.10, 15.65), (74.25, 15.65), (74.33, 15.30),
                    (74.25, 15.00), (74.10, 14.90), (73.95, 15.00), (73.80, 15.30), (73.68, 15.72)])
EXISTING_GOA = eid('Goa')


def add_enclave(y, ent, poly):
    fs = [f for f in S[y] if f[0] != ent]
    if any(f[0] == EXISTING_GOA for f in fs) and ent == GOA:
        return
    S[y] = carve(fs, poly) + [[ent, PORTUGAL, polys(poly)]]


for y in ['1530']:
    add_enclave(y, GOA, GOA_ISLANDS)
for y in ['1600', '1650', '1700', '1715']:
    add_enclave(y, GOA, GOA_OLD)
for y in ['1880', '1900', '1914', '1920', '1930', '1938', '1945', '1960']:
    add_enclave(y, GOA, GOA_FULL)
for y in ['1600', '1650', '1700', '1715', '1783', '1800', '1815', '1880', '1900', '1914', '1920',
          '1930', '1938', '1945', '1960', '1994']:
    add_enclave(y, MACAO, MACAO_POLY)

# ---------- 1603 : shogunat Tokugawa (base : 1600) ----------
snap_copy('1600', '1603')
for f in S['1603']:
    if f[0] == JAPAN_SENGOKU:
        f[0] = TOKUGAWA
    if f[1] == JAPAN_SENGOKU:
        f[1] = TOKUGAWA
C['1603'][str(TOKUGAWA)] = C['1600'][str(JAPAN_SENGOKU)]

bad = 0
for y in ['-52', '1494', '1500', '1510', '1530', '1600', '1603', '1650', '1700', '1715', '1783', '1800',
          '1815', '1880', '1900', '1914', '1920', '1930', '1938', '1945', '1960', '1994']:
    for f in S[y]:
        g = shape({'type': 'MultiPolygon', 'coordinates': f[2]})
        if not g.is_valid:
            f[2] = polys(make_valid(g))
            bad += 1
print('contours re-validés :', bad)
json.dump(D, open(DATA, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

# ---------- app.js : manches et villes ----------
ROUNDS = [
    [-52, 9, -52, "Alésia : Jules César achève la conquête de la Gaule",
     "Alesia: Julius Caesar completes the conquest of Gaul", ["Roman Gaul"]],
    [395, 1, 400, "Mort de Théodose : l’Empire romain est partagé entre Orient et Occident",
     "Death of Theodosius: the Roman Empire is split between East and West",
     ["Western Roman Empire", "Eastern Roman Empire"]],
    [1494, 1, 1494, "Fondation de La Isabela : Hispaniola devient la première colonie espagnole d’Amérique",
     "La Isabela is founded: Hispaniola becomes Spain’s first colony in the Americas", ["Hispaniola (Spain)"]],
    [1510, 11, 1510, "Afonso de Albuquerque prend Goa : début de l’Inde portugaise",
     "Afonso de Albuquerque takes Goa: the start of Portuguese India", ["Portuguese Goa"], 1511],
    [1603, 3, 1603, "Tokugawa Ieyasu devient shogun : le Japon est unifié après l’époque des daimyos en guerre",
     "Tokugawa Ieyasu becomes shogun: Japan is unified after the age of warring daimyo", ["Tokugawa shogunate"]],
]
CITIES = [
    [19.89, -71.08, 1494, "La Isabela", "La Isabela", [], 1498],
    [18.47, -69.89, 1496, "Saint-Domingue", "Santo Domingo", [], 0],
]
src = open(APP, encoding='utf8').read()
lines = src.split('\n')


def js(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


for r in ROUNDS:
    if js(r[3]) not in lines[1]:
        assert lines[1].endswith('];')
        lines[1] = lines[1][:-2] + ',' + js(r) + '];'
for c in CITIES:
    if js(c[3]) + ',' + js(c[4]) not in lines[0]:
        assert lines[0].endswith('];')
        lines[0] = lines[0][:-2] + ',' + js(c) + '];'
open(APP, 'w', encoding='utf8').write('\n'.join(lines))
print('ok', {y: len(S[y]) for y in ['-52', '1494', '1500', '1510', '1603']})
