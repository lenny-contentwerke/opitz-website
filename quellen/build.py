# Erzeugt index.html, llms.txt, robots.txt, sitemap.xml. Aufruf: python build.py ../opitz-entwurf
# Alle Texte, Projekte und Fragen stehen nur hier. Seite, strukturierte Daten und llms.txt entstehen daraus und bleiben so gleich.
import json, html, sys, math, time
O = sys.argv[1]
url = 'https://opitz-ausbau.de/'
plus = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>'
# Kürzel, Name, Foto, Text, Punkt im Raumbild (1920 x 1200)
L = [
 ('t', 'Trockenbau', 'trockenbau', 'Nichttragende Innenwände, Deckenverkleidungen und Dachausbau. Auf Wunsch mit erhöhtem Schall-, Wärme- und Brandschutz.', (430, 600)),
 ('m', 'Malerarbeiten', 'ekz-chemnitz1', 'Anstriche, Tapeten und besondere Oberflächen. Bei der Farbwahl beraten wir Sie.', (1130, 450)),
 ('b', 'Bodenbeläge', 'bodenverlegung', 'Linoleum, Laminat, Teppich, PVC und weitere Beläge, ausgewählt nach der Nutzung des Raums.', (1010, 960)),
 ('f', 'Fliesen', 'fliesenarbeiten', 'Keramik, Naturstein und Mosaik für Bäder, Küchen und Sanitäranlagen. Auch Alu-Dibond und andere Platten für Nassräume.', (1595, 400)),
 ('p', 'Maurer, Putz und WDVS', 'maurer-putzarbeiten', 'Von der kleinen Reparatur bis zur ganzen Fassade. Wir sanieren Wärmedämmverbundsysteme und bauen sie neu auf.', (1775, 740)),
 ('a', 'Akustik', 'spezialisierte-arbeiten', 'Akustikdecken und Akustikwände für Büros, Schulen, Praxen und Empfangsbereiche.', (1060, 150)),
 ('s', 'Brandschutz', 'irlbach2', 'Brandschutz im Innenausbau, zum Beispiel F90-Räume und Sanierungen im Bestand.', (780, 600))]
FAQ = [
 ('Wer baut Physiotherapiepraxen in Thüringen und Sachsen um?', 'Die Opitz Ausbaugesellschaft mbH aus Schmölln übernimmt den Innenausbau von Physiotherapie- und anderen Praxen. Ein Beispiel ist der Innenausbau einer Physiotherapie in Chemnitz für die Physium Leipzig GmbH ab November 2025, Dauer: ein Monat.'),
 ('Übernimmt Opitz Trockenbau für Filialisten und Handelsflächen?', 'Ja. Opitz baut Verkaufsräume, Servicebereiche und Empfangszonen aus. Beispiele sind der Innenausbau mit Akustikbau für Reifen Schulze in Schmölln in zwei Wochen und der Umbau des Autohauses Elitzsch in Kamenz in fünf Monaten.'),
 ('Hat Opitz Erfahrung mit Kliniken und Pflegeeinrichtungen?', 'Ja. Für die Reha-Fachklinik EUBIOS in Thalheim hat Opitz ab Februar 2025 Umbau und Sanierung mit Trockenbau, Innenputz und Dämmung ausgeführt. Das Projekt lief elf Monate.'),
 ('Welche Gewerke kommen aus einer Hand?', 'Trockenbau, Malerarbeiten, Bodenbeläge, Fliesen, Maurer- und Putzarbeiten einschließlich WDVS, Akustik und Brandschutz. Opitz koordiniert die Gewerke und erstellt den Bauablaufplan.'),
 ('In welcher Region arbeitet Opitz?', 'Der Sitz ist Schmölln in Thüringen. Das Einsatzgebiet liegt vorrangig in Mitteldeutschland und reicht bis zu einem Umkreis von etwa 160 Kilometern. Dazu gehören zum Beispiel Leipzig, Chemnitz, Dresden, Erfurt und Halle.'),
 ('Wie bekomme ich ein Angebot?', 'Über die kurze Anfrage auf dieser Seite oder telefonisch unter 034491 208699. Alles Weitere klären wir persönlich am Telefon.')]
# Branchen: Name, dazu Projekte (Name, Angaben, Fotos). Foto: Datei und Kürzel der sichtbaren Gewerke
BR = [
 ('Praxis', [('Physiotherapie in Chemnitz', 'Innenausbau für die Physium Leipzig GmbH, 1 Monat', [('physium-leipzig1', 'ta'), ('physium-leipzig6', 'mb'), ('physium-leipzig3', 'a'), ('physium-leipzig4', 'b')])]),
 ('Pflege und Reha', [('Reha-Fachklinik EUBIOS, Thalheim', 'Umbau und Sanierung mit Trockenbau, Putz und Dämmung, 11 Monate', [('thalheim16', 'ts'), ('thalheim15', 't'), ('thalheim11', 'p'), ('thalheim9', 't')])]),
 ('Handel', [('Reifen Schulze, Schmölln', 'Innenausbau mit Akustikbau, 2 Wochen', [('bild2', 'am'), ('bild3', 'a')]), ('Autohaus Elitzsch, Kamenz', 'Umbau mit Trockenbau und Malerarbeiten, 5 Monate', [('elitzsch3', 'ta'), ('elitzsch1', 't')])]),
 ('Büro und Industrie', [('BMW Batteriefabrik Irlbach', 'Für GOLDBECK Ost, 17 Monate, 1.450.880 Euro Bauvolumen', [('irlbach6', 'ba'), ('irlbach2', 'ts')]), ('Leitwarte der Wismut GmbH, Ronneburg', 'Trockenbau im Neubau, 10 Monate, 220.000 Euro Bauvolumen', [('wismut-ronneburg12', 'tb'), ('wismut-ronneburg20', 'm')])]),
 ('Öffentliches Gebäude', [('Burg Lauenstein', 'Umbau in Ferienwohnungen für das Staatliche Bauamt Bamberg, 239.000 Euro Bauvolumen', [('burg-lauenstein1', 't'), ('burg-lauenstein12', 'ts'), ('burg-lauenstein4', 'p')]), ('Büros und Empfang, Jena', 'Umbau und Fassadensanierung, 5 Monate', [('aa-jena-umbau-empfang', 'mb')])]),
 ('Hotel und Sport', [('Trainingszentrum RB Leipzig', 'Trockenbau im Neubau, 3 Monate, 113.670 Euro Bauvolumen', [('rb-leipzig4', 'tm'), ('rb-leipzig1', 'b'), ('rb-leipzig3', 't')]), ('Ahorn Hotel Friedrichroda', 'Umbau Indoorspielplatz mit Sanitäranlagen, 5 Monate', [('ahorn-hotel-friedrichroda10', 't'), ('ahorn-hotel-friedrichroda5', 'f')])]),
 ('Wohnungen', [('Mietwohnungen der EKZ Immobilien GmbH', 'Instandsetzung mehrerer Wohnungen, 13 Monate', [('ekz-chemnitz5', 'b'), ('ekz-chemnitz1', 'm'), ('ekz-chemnitz3', 't')]), ('Wielandstraße, Altenburg', 'Maler- und Bodenarbeiten für die Städtische Wohnungsgesellschaft, 4 Monate', [('swg-abg4', 'mb')])])]
PRO = {p[0]: p for b in BR for p in b[1]}
GROSS = ['Reifen Schulze, Schmölln', 'Physiotherapie in Chemnitz', 'Trainingszentrum RB Leipzig', 'Leitwarte der Wismut GmbH, Ronneburg', 'BMW Batteriefabrik Irlbach', 'Burg Lauenstein']
MEHR = [n for n in PRO if n not in GROSS]
B = ['Unbefristeter Vertrag', 'Überdurchschnittliche Bezahlung', 'Altersvorsorge, 100 % vom Arbeitgeber', 'Jobbike', 'Zuschuss zur Kita', 'Firmenwagen begrenzt privat nutzbar', 'Weiterbildung jedes Jahr', 'Arbeitskleidung und gutes Werkzeug', 'Sommerfest und Weihnachtsfeier']
svc = lambda n, d=None: {"@type": "Offer", "itemOffered": {"@type": "Service", "name": n, **({"description": d} if d else {})}}
ld = {"@context": "https://schema.org", "@graph": [
 {"@type": ["GeneralContractor", "LocalBusiness"], "@id": url+"#firma", "name": "Opitz Ausbaugesellschaft mbH", "url": url, "telephone": "+49 34491 208699", "email": "info@opitz-ausbau.de", "foundingDate": "2017-10",
  "founder": [{"@type": "Person", "name": "Steven Opitz", "jobTitle": "Geschäftsführer, staatlich geprüfter Techniker Hochbau"}, {"@type": "Person", "name": "Matthias Opitz", "jobTitle": "Tischlermeister, Fliesenlegermeister"}],
  "vatID": "DE315093555", "image": url+"img/wismut-ronneburg12.webp", "logo": url+"img/logo-dunkel.webp",
  "description": "Innenausbau aus einer Hand für Gewerbe, Praxen, Pflege und öffentliche Auftraggeber in Mitteldeutschland: Trockenbau, Maler, Boden, Fliesen, Putz und WDVS, Akustik, Brandschutz.",
  "address": {"@type": "PostalAddress", "streetAddress": "Industriering 11", "postalCode": "04626", "addressLocality": "Schmölln", "addressRegion": "Thüringen", "addressCountry": "DE"},
  "areaServed": [{"@type": "State", "name": n} for n in ("Thüringen", "Sachsen", "Sachsen-Anhalt")],
  "sameAs": ["https://www.facebook.com/opitzausbau/", "https://www.instagram.com/opitzausbaugesellschaft/", "https://www.linkedin.com/company/opitz-ausbaugesellschaft-mbh/"],
  "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Leistungen", "itemListElement": [svc(a, c) for k, a, b, c, q in L] + [svc(n) for n in ("Umbau von Physiotherapiepraxen", "Innenausbau für Filialisten", "Umbau von Pflege- und Reha-Einrichtungen", "Rahmenverträge für öffentliche Auftraggeber")]}},
 {"@type": "WebSite", "@id": url+"#website", "url": url, "name": "Opitz Ausbau", "inLanguage": "de-DE", "publisher": {"@id": url+"#firma"}},
 {"@type": "FAQPage", "@id": url+"#fragen", "inLanguage": "de-DE", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}]}
J = ''.join
esc = html.escape
ic = lambda d, g=22: f'<svg width="{g}" height="{g}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{d}"/></svg>'
TEL = 'M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2'
ZU = 'M6 6l12 12M18 6L6 18'; ZURUECK = 'M19 12H5M11 6l-6 6 6 6'
# Bauphasen im Scroll-Teil: Beginn, Ende (Scrollfortschritt, siehe PH in raum.js), Titel, Text
PH = [(.1, .238, 'Ständerwerk', 'Metallprofile im Abstand von 62,5 Zentimetern. Daran wird später jede Platte verschraubt.'),
 (.248, .362, 'Dämmung', 'Mineralwolle zwischen den Profilen. Je nach Raum geht es um Schall, Wärme oder Brandschutz.'),
 (.372, .522, 'Platten', 'Wände und Decke werden beplankt, die Fugen gespachtelt und geschliffen.'),
 (.532, .642, 'Farbe', 'Erst grundieren, dann streichen. Den Farbton stimmen wir vorher mit Ihnen ab.'),
 (.652, .752, 'Boden', 'Der Belag kommt nach der Farbe. So bekommt er beim Streichen nichts ab.'),
 (.762, .888, 'Übergabe', 'Alle Gewerke kamen von uns. Sie hatten die ganze Zeit einen Ansprechpartner.')]
# Einsatzgebiet: Orte mit Koordinaten und Seite der Beschriftung, Entfernung = Luftlinie ab Schmölln
ORTE = [('Leipzig', 51.340, 12.375, 'r'), ('Halle', 51.483, 11.970, 'l'), ('Dresden', 51.050, 13.738, 'o'), ('Chemnitz', 50.833, 12.921, 'r'), ('Zwickau', 50.718, 12.496, 'r'), ('Gera', 50.880, 12.083, 'o'), ('Jena', 50.928, 11.588, 'o'), ('Erfurt', 50.978, 11.029, 'o'), ('Magdeburg', 52.131, 11.640, 'r'), ('Plauen', 50.495, 12.138, 'r'), ('Hof', 50.313, 11.912, 'l'), ('Bayreuth', 49.946, 11.578, 'r'), ('Suhl', 50.609, 10.694, 'r'), ('Dessau', 51.835, 12.243, 'r')]
LA, LO = 50.895, 12.356
def km(a, o):
    f = math.radians; h = math.sin(f(a-LA)/2)**2+math.cos(f(a))*math.cos(f(LA))*math.sin(f(o-LO)/2)**2; return 2*6371*math.asin(math.sqrt(h))
def karte():
    m = 1.5; X = lambda o: 280+(o-LO)*111.32*math.cos(math.radians(LA))*m; Y = lambda a: 260-(a-LA)*111.32*m; t = ''
    for n, a, o, s in ORTE:
        x, y = X(o), Y(a); dx, dy, an = {'r': (12, 5, 'start'), 'l': (-12, 5, 'end'), 'o': (0, -13, 'middle')}[s]
        t += f'<g class="ort" tabindex="0" role="button" data-n="{n}" data-km="{km(a, o):.0f}" data-x="{x:.0f}" data-y="{y:.0f}" aria-label="{n}, {km(a, o):.0f} Kilometer Luftlinie"><circle cx="{x:.0f}" cy="{y:.0f}" r="20" fill="transparent"/><circle class="p" cx="{x:.0f}" cy="{y:.0f}" r="4.5"/><text x="{x+dx:.0f}" y="{y+dy:.0f}" text-anchor="{an}">{n}</text></g>'
    return f'<svg viewBox="0 0 560 520" class="karte" role="group" aria-label="Einsatzgebiet rund um Schmölln"><circle cx="280" cy="260" r="{160*m:.0f}" class="kreis"/><circle cx="280" cy="260" r="{80*m:.0f}" class="kreis innen"/><line id="strecke" x1="280" y1="260" x2="280" y2="260"/>{t}<circle cx="280" cy="260" r="8" class="sitz"/><text x="294" y="248" class="st">Schmölln</text></svg>'
kachel = lambda n, i: f'<li class="k{i}"><button type="button" class="projekt" data-p="{esc(n)}"><img src="img/{PRO[n][2][0][0]}.webp" alt="" loading="lazy"><span class="glas schild"><b>{esc(n)}</b><span>{esc(PRO[n][1])}</span></span></button></li>'
KURZ = {'m': 'Maler', 'b': 'Boden', 'p': 'Putz, WDVS'}
daten = dict(branchen=[[b, [p[0] for p in ps]] for b, ps in BR], projekte={n: [p[1], p[2]] for n, p in PRO.items()}, gewerke={k: [a, b, c, q] for k, a, b, c, q in L})
V = str(int(time.time()))
NAV = J(f'<a href="#{a}">{b}</a>' for a, b in (('projekte', 'Projekte'), ('leistungen', 'Leistungen'), ('unternehmen', 'Unternehmen'), ('karriere', 'Karriere')))
HONIG = '<label class="honig" aria-hidden="true">Bitte leer lassen<input name="website" tabindex="-1" autocomplete="off"></label>'
page = f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Innenausbau und Trockenbau aus einer Hand | Opitz Ausbau, Schmölln</title>
<meta name="description" content="Innenausbau für Praxen, Pflege, Handel, Büro und öffentliche Auftraggeber in Thüringen und Sachsen. Trockenbau, Maler, Boden, Fliesen, Akustik. Jetzt anfragen.">
<!-- ENTWURF: vor dem Livegang die noindex-Zeile entfernen -->
<meta name="robots" content="noindex">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:title" content="Opitz Ausbau: Innenausbau aus einer Hand"><meta property="og:image" content="{url}raum/quer7.webp"><meta name="theme-color" content="#0a0a0c">
<link rel="icon" href="img/icon.svg" type="image/svg+xml">
<link rel="preload" href="fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="raum/quer0.webp" as="fetch" crossorigin media="(min-aspect-ratio:4/5)"><link rel="preload" href="raum/hoch0.webp" as="fetch" crossorigin media="(max-aspect-ratio:4/5)">
<link rel="stylesheet" href="style.css?v={V}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<a class="skip" href="#anfrage">Direkt zur Anfrage</a>
<header id="kopf" class="glas dick">
 <div class="zeile"><a class="logo" href="#top" aria-label="Opitz Ausbau, zum Seitenanfang"><img src="img/logo-weiss.webp" alt="Opitz Ausbaugesellschaft mbH" width="520" height="200"><img class="d" src="img/logo-dunkel.webp" alt="" width="520" height="200"></a>
 <nav aria-label="Hauptmenü">{NAV}</nav>
 <a class="rund" href="tel:+4934491208699" aria-label="Anrufen: 034491 208699">{ic(TEL, 20)}<span>034491 208699</span></a>
 <a class="btn klein" href="#anfrage">Anfragen</a>
 <button type="button" class="rund mehr" aria-expanded="false" aria-controls="menue" aria-label="Menü"><i></i><i></i></button></div>
 <div class="auf" id="menue"><div>{NAV}<a href="#fragen">Fragen</a></div></div>
</header>
<main id="top">
<div id="buehne">
 <div class="stage"><canvas id="szene" aria-hidden="true"></canvas><div class="abdunkeln" id="abdunkeln"></div>
  <div class="start" id="start"><h1>Innenausbau aus einer Hand.</h1><p>Für Praxen, Pflege, Handel, Büro und öffentliche Auftraggeber in Thüringen und Sachsen.</p><div class="reihe"><a class="btn" href="#anfrage">Anfrage stellen</a><a class="btn hell" href="tel:+4934491208699">{ic(TEL, 20)}Anrufen</a></div></div>
  <div class="glas phase" id="phase" aria-hidden="true"><div class="inhalt"><div><h2></h2><p></p></div></div><div class="balken">{J('<i><b></b></i>' for _ in PH)}</div></div>
 </div>
 <section id="ausbau" aria-label="So entsteht ein Innenausbau">{J(f'<div class="nur-vorlesen"><h2>{t}</h2><p>{x}</p></div>' for a, b, t, x in PH)}</section>
 <section id="anfrage" aria-label="Anfrage">
  <form id="konf" class="glas dick karte-form" name="anfrage" method="POST" data-netlify="true" netlify-honeypot="website" novalidate>
   <input type="hidden" name="form-name" value="anfrage"><input type="hidden" name="branche" id="f-branche"><input type="hidden" name="zeitraum" id="f-zeit">{HONIG}
   <div class="waage" id="waage" role="img" aria-label="Schritt 1 von 4"><div class="libelle"><i class="blase"></i></div></div>
   <div class="schritte" id="schritte">
    <fieldset class="schritt" data-s="0"><legend tabindex="-1">Was bauen wir für Sie aus?</legend><div class="wahl" id="branchen">{J(f'<button type="button" aria-pressed="false">{b}</button>' for b, _ in BR)}</div></fieldset>
    <fieldset class="schritt" data-s="1" hidden><legend tabindex="-1">Welche Arbeiten brauchen Sie?</legend>
     <div class="chips" id="gewerke">{J(f'<label><input type="checkbox" name="gewerke" value="{a}" data-g="{k}"><span>{KURZ.get(k, a)}</span></label>' for k, a, *_ in L)}<label><input type="checkbox" name="gewerke" value="Komplettausbau" id="g-alles"><span>Alles aus einer Hand</span></label></div>
     <button type="button" class="beispiel" id="beispiel"><span class="foto"></span><span class="t"><b></b><span></span></span></button>
     <div class="reihe"><button type="button" class="btn" data-go="2">Weiter</button><button type="button" class="rund" data-go="0" aria-label="Zurück">{ic(ZURUECK)}</button></div></fieldset>
    <fieldset class="schritt" data-s="2" hidden><legend tabindex="-1">Wann soll es losgehen?</legend><div class="wahl eine" id="zeiten">{J(f'<button type="button" aria-pressed="false">{z}</button>' for z in ('So bald wie möglich', 'In 1 bis 3 Monaten', 'Später'))}</div><div class="reihe"><button type="button" class="rund" data-go="1" aria-label="Zurück">{ic(ZURUECK)}</button></div></fieldset>
    <fieldset class="schritt" data-s="3" hidden><legend tabindex="-1">Wen rufen wir an?</legend>
     <label class="feld" for="f-name">Firma oder Name<input id="f-name" name="name" autocomplete="organization" required maxlength="60"></label><label class="feld" for="f-tel">Telefon<input id="f-tel" name="telefon" type="tel" autocomplete="tel" required></label>
     <label class="feld" for="f-text">Worum geht es? (freiwillig)<textarea id="f-text" name="nachricht" rows="2" placeholder="Praxis mit 140 m², Trennwände und neuer Boden"></textarea></label>
     <div class="reihe"><button class="btn">Anfrage senden</button><button type="button" class="rund" data-go="2" aria-label="Zurück">{ic(ZURUECK)}</button></div>
     <p class="fein">Ihre Angaben nutzen wir nur für diese Anfrage. <a href="{url}datenschutz/">Datenschutz</a></p></fieldset>
    <div class="schritt fertig" data-s="4" hidden><h2 tabindex="-1" id="danke"></h2><p id="danke-text"></p><div class="reihe"><button type="button" class="btn hell" id="nochmal">Neu anfangen</button></div></div>
   </div>
   <div class="meldung" role="status"></div>
  </form>
 </section>
</div>

<section class="band" id="projekte"><div class="in">
 <div class="titel"><h2>Projekte</h2><p>Eine Auswahl seit 2024. Tippen Sie auf ein Bild, dann sehen Sie mehr.</p></div>
 <ul class="bento">{J(kachel(n, i) for i, n in enumerate(GROSS))}</ul>
 <ul class="bento klein" id="weitere" hidden>{J(kachel(n, 'x') for n in MEHR)}</ul>
 <button type="button" class="btn grau" id="alle">{len(MEHR)} weitere Projekte</button>
</div></section>

<section class="band" id="leistungen"><div class="in">
 <div class="titel"><h2>Unsere sieben Gewerke</h2><p>Wände, Decke, Boden: Tippen Sie auf eine Fläche.</p></div>
 <div class="reiter" role="tablist" aria-label="Gewerke">{J(f'<button type="button" role="tab" id="tab-{k}" aria-controls="gk" aria-selected="false" tabindex="-1" data-g="{k}">{a}</button>' for k, a, *_ in L)}</div>
 <div class="modell" id="modell"><div class="fenster"><div class="bild"><img src="raum/fertig_tag.webp" alt="Fertig ausgebauter Raum mit allen Gewerken" loading="lazy" width="1920" height="1200"><div class="schatten"></div>{J(f'<button type="button" class="punkt" data-g="{k}" tabindex="-1" aria-hidden="true" style="left:{q[0]/19.2:.2f}%;top:{q[1]/12:.2f}%"><i></i></button>' for k, a, b, c, q in L)}</div></div>
  <div class="glas gk" id="gk" role="tabpanel"><img alt="" width="96" height="96"><div><h3></h3><p></p></div></div></div>
</div></section>

<section class="band dunkel" id="fortschritt"><div class="lichter" aria-hidden="true"><i></i><i></i></div><div class="in fort">
 <div><h2>Jeden Tag sehen, wie weit wir sind</h2><p>Wir dokumentieren unsere Baustellen mit einer Software. Sie bekommen den aktuellen Stand, auf Wunsch mit Fotos, und müssen dafür nicht hinfahren.</p></div>
 <figure><div class="vn" id="vn"><img src="img/ahorn-hotel-friedrichroda10.webp" alt="Beplankter Einbau in der Halle des Ahorn Hotels Friedrichroda" loading="lazy"><img class="oben" src="img/ahorn-hotel-friedrichroda9.webp" alt="Derselbe Einbau als offenes Ständerwerk" loading="lazy"><span class="glas marke l">Ständerwerk</span><span class="glas marke r">Beplankt</span><div class="griff"><i class="glas">{ic("M9 7l-5 5 5 5M15 7l5 5-5 5", 30)}</i></div><input type="range" min="0" max="100" value="50" id="vn-regler" aria-label="Bauphasen vergleichen"></div><figcaption>Ahorn Hotel Friedrichroda, Umbau des Indoorspielplatzes, 2025</figcaption></figure>
</div></section>

<section class="band" id="unternehmen"><div class="lichter hell" aria-hidden="true"><i></i><i></i></div><div class="in">
 <div class="titel"><h2>Familienbetrieb aus Schmölln</h2></div>
 <div class="firma">
  <figure class="chef"><img src="img/steven-opitz-portrait.webp" alt="Steven Opitz, Geschäftsführer" loading="lazy"><figcaption class="glas schild"><b>Steven Opitz</b><span>Geschäftsführer, staatlich geprüfter Techniker im Hochbau</span></figcaption></figure>
  <div class="glas hellglas text"><p class="gross">2017 hat Steven Opitz die Firma mit Matthias Opitz gegründet, Tischlermeister und Fliesenlegermeister.</p><p>Wir betreuen Sie persönlich über die gesamte Bauzeit. Ein Ansprechpartner koordiniert alle Gewerke und hält die Absprachen mit Ihnen fest.</p></div>
  <div class="gebiet"><div class="kopfz"><h3>Einsatzgebiet</h3><p id="km" aria-live="polite">Rund 160 Kilometer um Schmölln</p></div>{karte()}</div>
  <div class="glas hellglas rahmen"><h3>Rahmenverträge</h3><p>Für Behörden, öffentliche Einrichtungen und Unternehmen mit mehreren Standorten.</p><ul>{''.join(f'<li>{ic("M5 12.5l4.5 4.5L19 7.5")}{t}</li>' for t in ('Feste Einheitspreise für einen festgelegten Zeitraum', 'Leistungsverzeichnis erstellen wir', 'Bauablaufplan erstellen wir'))}</ul><a class="btn" href="#anfrage">Rahmenvertrag anfragen</a></div>
 </div>
</div></section>

<section class="band" id="karriere"><div class="in">
 <figure class="team"><img src="img/gruppenfoto.webp" alt="Das Team der Opitz Ausbaugesellschaft vor den Firmenfahrzeugen" loading="lazy"></figure>
 <div class="job"><div><h2>Arbeiten bei Opitz</h2><p class="gross">Name und Telefonnummer genügen. Anne Röhner meldet sich innerhalb von 2 Werktagen bei dir.</p><ul class="vorteile">{J(f'<li>{x}</li>' for x in B)}</ul></div>
 <form id="bewerbung" class="glas hellglas" name="bewerbung" method="POST" data-netlify="true" netlify-honeypot="website" novalidate><input type="hidden" name="form-name" value="bewerbung">{HONIG}
  <label class="feld" for="b-job">Ich bin<select id="b-job" name="beruf"><option>Trockenbauer</option><option>Maurer oder Hochbaufacharbeiter</option><option>Maler</option><option>Bodenleger</option><option>Fliesenleger</option><option>auf der Suche nach einer Ausbildung</option><option>an einem Praktikum interessiert</option></select></label>
  <label class="feld" for="b-name">Name<input id="b-name" name="name" autocomplete="name" required></label><label class="feld" for="b-tel">Telefon<input id="b-tel" name="telefon" type="tel" autocomplete="tel" required></label>
  <button class="btn">Bewerbung senden</button><p class="fein">Wir nutzen deine Angaben nur für die Bewerbung. <a href="{url}datenschutz/">Datenschutz</a></p><div class="meldung" role="status"></div></form></div>
</div></section>

<section class="band" id="fragen"><div class="in faq"><h2>Häufige Fragen</h2><div>{J(f'<details><summary>{q}{plus}</summary><p>{a}</p></details>' for q, a in FAQ)}</div></div></section>
</main>
<footer id="kontakt"><div class="lichter" aria-hidden="true"><i></i><i></i></div><div class="in">
 <p class="ruf">Lieber telefonieren?</p><a class="nummer" href="tel:+4934491208699">034491 208699</a>
 <div class="fuss"><address>Opitz Ausbaugesellschaft mbH<br>Industriering 11, 04626 Schmölln<br><a href="mailto:info@opitz-ausbau.de">info@opitz-ausbau.de</a></address><div class="links"><a href="https://www.instagram.com/opitzausbaugesellschaft/">Instagram</a><a href="https://www.facebook.com/opitzausbau/">Facebook</a><a href="https://www.linkedin.com/company/opitz-ausbaugesellschaft-mbh/">LinkedIn</a><a href="{url}impressum/">Impressum</a><a href="{url}datenschutz/">Datenschutz</a></div></div>
 <p class="foerder">Gemäß der Beratungsrichtlinie des Freistaates Thüringen erhält das Unternehmen eine Förderung für Beratungen und Prozessbegleitungen, die Strategien zum Aufbau bzw. für eine nachhaltige positive Entwicklung und Sicherung von KMU unterstützen. Die Förderung erfolgt aus Mitteln des Europäischen Sozialfonds Plus und aus Mitteln des Freistaats Thüringen.</p>
</div></footer>
<dialog id="galerie" aria-labelledby="g-name"><div class="glas dick rahm"><button type="button" class="rund zu" aria-label="Schließen">{ic(ZU)}</button><div class="gross"></div><div class="unten"><div><h2 id="g-name"></h2><p></p></div><div class="minis"></div></div></div></dialog>
<script type="application/json" id="daten">{json.dumps(daten, ensure_ascii=False)}</script>
<script>window.PHASEN={json.dumps([list(p) for p in PH], ensure_ascii=False)}</script>
<script src="raum/geo.js?v={V}"></script><script src="js/raum.js?v={V}"></script><script src="js/app.js?v={V}"></script>
</body></html>'''
w = lambda n, t: open(f'{O}/{n}', 'w', encoding='utf8').write(t)
w('index.html', page)
w('llms.txt', '# Opitz Ausbaugesellschaft mbH\n\n> Innenausbau aus einer Hand für Gewerbe, Praxen, Pflege und öffentliche Auftraggeber. Sitz: Industriering 11, 04626 Schmölln, Thüringen. Telefon 034491 208699. Einsatzgebiet bis etwa 160 km um Schmölln.\n\n## Leistungen\n' + J(f'- {a}: {c}\n' for k, a, b, c, q in L) + '\n## Referenzen\n' + J(f'- {n}: {p[1]}\n' for n, p in PRO.items()) + '\n## Häufige Fragen\n' + J(f'### {q}\n{a}\n\n' for q, a in FAQ))
w('robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {url}sitemap.xml\n')
w('sitemap.xml', f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{url}</loc></url></urlset>\n')
