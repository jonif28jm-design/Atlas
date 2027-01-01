# Noticias de todos los países a partir de los archivos públicos de GDELT (https://www.gdeltproject.org)
import collections, datetime as dt, html, io, json, re, urllib.parse, urllib.request, zipfile

BASE = 'http://data.gdeltproject.org/gdeltv2/'
PAISES = 'https://cdn.jsdelivr.net/npm/world-countries@5.1.0/countries.json'
IDIOMAS = {'spa': 'es', 'eng': 'en', 'por': 'pt', 'fra': 'fr', 'deu': 'de', 'ita': 'it', 'rus': 'ru',
           'zho': 'zh', 'jpn': 'ja', 'ara': 'ar', 'hin': 'hi'}
TRADUCIBLES = ['en', 'pt', 'fr', 'it', 'de', 'ru', 'zh', 'ar', 'ja']  # en orden de preferencia
# GDELT usa códigos FIPS; acá se pasan a ISO
FIPS = dict(x.split(':') for x in '''AA:AW AC:AG AE:AE AF:AF AG:DZ AJ:AZ AL:AL AM:AM AN:AD AO:AO AR:AR AS:AU AU:AT BA:BH BB:BB BC:BW
BD:BM BE:BE BF:BS BG:BD BH:BZ BK:BA BL:BO BM:MM BN:BJ BO:BY BP:SB BR:BR BT:BT BU:BG BX:BN BY:BI CA:CA CB:KH CD:TD CE:LK CF:CG CG:CD
CH:CN CI:CL CJ:KY CM:CM CN:KM CO:CO CS:CR CT:CF CU:CU CV:CV CY:CY DA:DK DJ:DJ DO:DM DR:DO EC:EC EG:EG EI:IE EK:GQ EN:EE ER:ER ES:SV
ET:ET EZ:CZ FG:GF FI:FI FJ:FJ FM:FM FP:PF FR:FR GA:GM GB:GA GG:GE GH:GH GJ:GD GL:GL GM:DE GP:GP GQ:GU GR:GR GT:GT GV:GN GY:GY GZ:PS
HA:HT HK:HK HO:HN HR:HR HU:HU IC:IS ID:ID IN:IN IR:IR IS:IL IT:IT IV:CI IZ:IQ JA:JP JM:JM JO:JO KE:KE KG:KG KN:KP KR:KI KS:KR KU:KW
KZ:KZ LA:LA LE:LB LG:LV LH:LT LI:LR LO:SK LS:LI LT:LS LU:LU LY:LY MA:MG MB:MQ MC:MO MD:MD MF:YT MG:MN MI:MW MJ:ME MK:MK ML:ML MN:MC
MO:MA MP:MU MR:MR MT:MT MU:OM MV:MV MX:MX MY:MY MZ:MZ NC:NC NG:NE NH:VU NI:NG NL:NL NO:NO NP:NP NR:NR NS:SR NU:NI NZ:NZ OD:SS PA:PY
PE:PE PK:PK PL:PL PM:PA PO:PT PP:PG PS:PW PU:GW QA:QA RE:RE RI:RS RM:MH RP:PH RO:RO RQ:PR RS:RU RW:RW SA:SA SC:KN SE:SC SF:ZA SG:SN
SI:SI SL:SL SM:SM SN:SG SO:SO SP:ES ST:LC SU:SD SW:SE SY:SY SZ:CH TD:TT TH:TH TI:TJ TN:TO TO:TG TP:ST TS:TN TT:TL TU:TR TV:TV TW:TW
TX:TM TZ:TZ UG:UG UK:GB UP:UA US:US UV:BF UY:UY UZ:UZ VC:VC VE:VE VM:VN VQ:VI VT:VA WA:NA WE:PS WS:WS WZ:SZ YM:YE ZA:ZM ZI:ZW'''.split())
# direcciones y títulos que no son noticias o son de poco interés
MALAS_URL = ('/category/', '/categoria/', '/tag/', '/tags/', '/author/', '/autor/', '/seccion/', 'horoscop', 'loteria', 'lottery')
RELLENO = re.compile(r'hor[óo]scop|quiniela|loter[íi]a|lottery|sorteo|mega.?sena|\bquina\b|lotof[áa]cil|\banime\b|manga|'
                     r'pron[óo]stico del tiempo|brand new|new in box|free shipping|for sale|en venta|previs[ãa]o do tempo|weather forecast|obituar|crossword|wordle', re.I)

def titulo_limpio(t, dominio):
    # saca el nombre del medio pegado al final ("Título – Medio")
    marca = re.sub(r'[^a-z0-9]', '', dominio.lower().replace('www.', '').split('.')[0])
    partes = re.split(r'\s+[-–—|]\s+', t)
    while len(partes) > 1:
        cola = re.sub(r'[^a-z0-9]', '', partes[-1].lower())
        if cola and (cola in marca or marca in cola):
            partes.pop()
        else:
            break
    return ' - '.join(partes)

def es_noticia(titulo, url, idioma):
    ruta = urllib.parse.urlparse(url).path.strip('/')
    minimo = 10 if idioma in ('zh', 'ja') else 30
    return (len(titulo) >= minimo and len(titulo) <= 220 and len(ruta) >= 12
            and not any(m in url.lower() for m in MALAS_URL) and not RELLENO.search(titulo))

def filas(texto):
    for linea in texto.split('\n'):
        c = linea.split('\t')
        if len(c) < 27:
            continue
        m = re.search(r'<PAGE_TITLE>(.*?)</PAGE_TITLE>', c[26])
        if not m:
            continue
        lugares = [x.split('#') for x in c[9].split(';') if x.count('#') >= 3]
        cuenta = collections.Counter(x[2] for x in lugares if x[2])
        if not cuenta:
            continue
        pais, n = cuenta.most_common(1)[0]
        if n < 0.7 * sum(cuenta.values()) or pais not in FIPS:
            continue
        idioma = re.search(r'srclc:(\w+)', c[25])
        idioma = IDIOMAS.get(idioma.group(1) if idioma else 'eng')
        if not idioma:
            continue
        dominio, url = c[3], c[4]
        titulo = titulo_limpio(html.unescape(m.group(1)).strip(), dominio)
        if url.startswith(('http://', 'https://')) and es_noticia(titulo, url, idioma):
            yield FIPS[pais], idioma, c[1][:10], titulo, url, dominio

def bajar(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'TERRAQIA news reader'})
    return urllib.request.urlopen(req, timeout=120).read()

def elegir(candidatas, iso, cuantas):
    # primero los medios del propio país, después lo más nuevo; como mucho 2 notas por medio
    sufijo = '.' + ('uk' if iso == 'GB' else iso.lower())
    candidatas.sort(key=lambda x: (x[3].endswith(sufijo), x[0]), reverse=True)
    por_medio, vistos, res = collections.Counter(), set(), []
    for sello, titulo, url, dominio in candidatas:
        # las páginas de productos en venta no son noticias (también limpia lo guardado antes)
        if url in vistos or titulo.lower() in vistos or por_medio[dominio] >= 2 or RELLENO.search(titulo) or 'motorward.' in url:
            continue
        vistos.update([url, titulo.lower()])
        por_medio[dominio] += 1
        res.append((sello, titulo, url))
        if len(res) == cuantas:
            break
    return res

def actualizar(out, preparar, traducir, ahora=None):
    ahora = ahora or dt.datetime.now(dt.timezone.utc)
    viejo = out.get('_mundo', {})
    marca = out.get('_mundo_hora')
    # alcanza con renovar cada 6 horas
    if viejo and marca and ahora - dt.datetime.fromisoformat(marca) < dt.timedelta(hours=5, minutes=30):
        print('Mundo: todavía está al día')
        return
    codigos = {p['cca2']: p['ccn3'] for p in json.loads(bajar(PAISES)) if p.get('ccn3')}
    fin = ahora.replace(minute=0, second=0, microsecond=0) - dt.timedelta(hours=1)
    juntas = collections.defaultdict(list)  # (ISO, idioma) -> candidatas
    leidos = 0
    for h in range(8 if viejo else 24):
        sello = (fin - dt.timedelta(hours=h)).strftime('%Y%m%d%H%M%S')
        for tipo in ('.gkg.csv.zip', '.translation.gkg.csv.zip'):
            try:
                z = zipfile.ZipFile(io.BytesIO(bajar(BASE + sello + tipo)))
                texto = z.read(z.namelist()[0]).decode('utf-8', 'replace')
            except Exception as e:
                print('FALLO GDELT', sello, tipo, e)
                continue
            leidos += 1
            for iso, idioma, cuando, titulo, url, dominio in filas(texto):
                juntas[iso, idioma].append((cuando, titulo, url, dominio))
    if not leidos:
        raise RuntimeError('No se pudo leer ningún archivo de GDELT')
    # lo de los últimos 3 días se conserva, así los países con pocas noticias no quedan vacíos
    limite = (ahora - dt.timedelta(days=3)).strftime('%Y%m%d%H')
    por_codigo = {v: k for k, v in codigos.items()}
    for ccn3, idiomas in viejo.items():
        for idioma, items in idiomas.items():
            if idioma != 'tr' and ccn3 in por_codigo:
                for fecha, titulo, url, cuando in items:
                    if cuando >= limite:
                        juntas[por_codigo[ccn3], idioma].append((cuando, titulo, url, urllib.parse.urlparse(url).netloc.replace('www.', '')))
    mundo = collections.defaultdict(dict)
    for (iso, idioma), candidatas in juntas.items():
        if iso in codigos:
            elegidas = elegir(candidatas, iso, 6 if idioma == 'es' else 3)
            mundo[codigos[iso]][idioma] = [[f'{s[6:8]}/{s[4:6]}', t, u, s] for s, t, u in elegidas]
    # completar con traducciones al español donde hay menos de 5 notas en español
    hechas = {x[2]: x[1] for v in viejo.values() for x in v.get('tr', [])}
    indice, nuevas = None, 0
    for ccn3, idiomas in mundo.items():
        faltan = 5 - len(idiomas.get('es', []))
        tr = []
        for idioma in TRADUCIBLES:
            for fecha, titulo, url, cuando in idiomas.get(idioma, []):
                if len(tr) >= faltan:
                    break
                try:
                    if url not in hechas:
                        if indice is None:
                            indice = preparar()
                        hechas[url] = traducir(titulo, idioma, indice)
                        nuevas += 1
                    tr.append([fecha, hechas[url], url, cuando])
                except Exception as e:
                    print('SIN TRADUCIR', ccn3, idioma, e)
                    out['_error_mundo'] = f'{ccn3} {idioma}: {type(e).__name__}: {e}'[:300]
        if tr:
            idiomas['tr'] = tr
    out['_mundo'] = dict(mundo)
    out['_mundo_hora'] = ahora.isoformat()
    print(f'Mundo: {leidos} archivos, {len(mundo)} países, {nuevas} titulares traducidos')
