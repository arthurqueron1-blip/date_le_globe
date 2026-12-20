#!/usr/bin/env python3
"""Génère en/index.html (version anglaise indexable) à partir de index.html.

À relancer après chaque modification de index.html :
    python3 outils/genere-en.py
"""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / "index.html").read_text(encoding="utf-8")


def sub(pattern, repl, s, flags=re.S):
    out, n = re.subn(pattern, lambda m: repl, s, count=1, flags=flags)
    if n != 1:
        raise SystemExit(f"Motif introuvable dans index.html : {pattern[:60]}")
    return out


s = src
s = sub(r'<html lang="fr">', '<html lang="en" data-page-lang="en">', s)
s = sub(r"<title>.*?</title>", "<title>Date le globe: guess the year of a historical map</title>", s)
s = sub(r'<meta name="description" content="[^"]*">',
        '<meta name="description" content="Date le globe: a free game where you guess the year of a historical globe from its borders and cities, from 500 BC to 2020. 5 rounds, narrow your year range to score more.">', s)
s = sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="https://dateleglobe.fr/en/">', s)
s = sub(r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Date le globe: guess the year of the map">', s)
s = sub(r'<meta property="og:description" content="[^"]*">',
        '<meta property="og:description" content="A globe, borders, cities: what year is it? Free game, from 500 BC to 2020.">', s)
s = sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="https://dateleglobe.fr/en/">', s)
s = sub(r'<meta property="og:locale" content="fr_FR">', '<meta property="og:locale" content="en_US"><meta property="og:locale:alternate" content="fr_FR">', s)
s = sub(r'<meta property="og:image:alt" content="[^"]*">', '<meta property="og:image:alt" content="Historical globe from the game Date le globe">', s)
s = sub(r'"@type":"WebSite","name":"Date le globe","url":"https://dateleglobe.fr/","inLanguage":"fr"',
        '"@type":"WebSite","name":"Date le globe","url":"https://dateleglobe.fr/en/","inLanguage":"en"', s)
s = sub(r'"@type":"VideoGame","name":"Date le globe","url":"https://dateleglobe.fr/","description":"[^"]*"',
        '"@type":"VideoGame","name":"Date le globe","url":"https://dateleglobe.fr/en/","description":"Free guessing game: find the year of a historical globe from its borders and cities, from 500 BC to 2020."', s)
s = sub(r'"genre":\["Quiz","Histoire","Géographie"\]', '"genre":["Quiz","History","Geography"]', s)
s = sub(r'<label for="lang" id="lglab">Langue</label>', '<label for="lang" id="lglab">Language</label>', s)
s = sub(r'<p class="sub" id="intro">.*?</p>',
        '<p class="sub" id="intro">A globe, borders, cities. What year is it, between 500 BC and 2020? Rotate it and look for clues.</p>', s)
s = sub(r'<footer class="about">.*?</footer>', '''<footer class="about">
<h2>About the game</h2>
<p><strong>Date le globe</strong> is a free history guessing game. A 3D globe shows the world’s borders, state names and cities at a hidden year between 500 BC and 2020. Spin it, look for clues (empires, colonies, cities already founded), then set a year range with the two sliders: the narrower and more accurate it is, the more points you score, up to 5,000 per round.</p>
<h2>How to play</h2>
<p>1. Look at the globe and hover over states to see their names. 2. Move the two sliders to frame the year. 3. Lock it in: the game reveals the dated historical event behind the globe and what changed on the map. 5 rounds per game. The interface is available in 9 languages; historical texts are in English and French.</p>
<nav class="links" aria-label="Site pages"><a href="/" hreflang="fr" lang="fr">Version française</a> · <a href="/comment-jouer/" hreflang="fr">How to play (in French)</a> · <a href="/faq/" hreflang="fr">FAQ (in French)</a></nav>
</footer>''', s)

m = re.search(r'<nav class="topbar" aria-label="Navigation principale">(.*?)<ul>.*?</ul></div></nav>', s, re.S)
if not m:
    raise SystemExit("Motif introuvable dans index.html : barre de navigation")
s = s.replace(m.group(0), '<nav class="topbar" aria-label="Main navigation">' + m.group(1).replace('href="/"', 'href="/en/"', 1) + '<ul><li><a href="/en/" aria-current="page">Play</a></li><li><a href="/comment-jouer/" hreflang="fr">How to play</a></li><li><a href="/faq/" hreflang="fr">FAQ</a></li><li><a href="/" hreflang="fr" lang="fr">Français</a></li></ul></div></nav>', 1)

out = ROOT / "en" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(s, encoding="utf-8")
print(f"Écrit : {out.relative_to(ROOT)}")
