# Lee los RSS de cada país y guarda los titulares en news.json
import importlib, io, json, html, pathlib, site, subprocess, sys, zipfile, urllib.request, datetime as dt
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

# código de país: (idioma, fuentes en orden de preferencia)
FEEDS = {
    '566': ('en', ['https://punchng.com/feed/', 'https://www.vanguardngr.com/feed/']),
    '032': ('es', ['https://tn.com.ar/rss.xml', 'https://www.lanacion.com.ar/arc/outboundfeeds/rss/?outputType=xml']),
    '076': ('pt', ['https://g1.globo.com/rss/g1/']),
    '484': ('es', ['https://www.reforma.com/rss/portada.xml', 'https://www.jornada.com.mx/rss/edicion.xml']),
    '152': ('es', ['https://www.lanacion.cl/feed/', 'https://www.theclinic.cl/feed/', 'https://www.ciperchile.cl/feed/']),
    '710': ('en', ['https://mg.co.za/feed/', 'http://rss.iol.io/iol/news/south-africa', 'https://www.dailymaverick.co.za/dmrss/']),
    '724': ('es', ['https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada', 'https://www.rtve.es/rss/temas_noticias.xml', 'https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml']),
    '840': ('en', ['https://feeds.npr.org/1001/rss.xml', 'https://www.cbsnews.com/latest/rss/main']),
    '170': ('es', ['https://www.eltiempo.com/rss/colombia.xml', 'https://www.elespectador.com/arc/outboundfeeds/rss/?outputType=xml', 'https://www.semana.com/arc/outboundfeeds/rss/?outputType=xml']),
    '604': ('es', ['https://rpp.pe/rss', 'https://elcomercio.pe/arc/outboundfeeds/rss/?outputType=xml', 'https://andina.pe/agencia/rss']),
    '826': ('en', ['https://feeds.bbci.co.uk/news/uk/rss.xml', 'https://www.theguardian.com/uk/rss']),
    '250': ('fr', ['https://www.lemonde.fr/rss/une.xml', 'https://www.france24.com/fr/france/rss']),
    '276': ('de', ['https://www.tagesschau.de/index~rss2.xml', 'https://rss.dw.com/rdf/rss-de-all']),
    '380': ('it', ['https://www.ansa.it/sito/ansait_rss.xml']),
    '392': ('ja', ['https://www.asahi.com/rss/asahi/newsheadlines.rdf', 'https://news.yahoo.co.jp/rss/topics/top-picks.xml']),
    '124': ('en', ['https://www.cbc.ca/webfeed/rss/rss-topstories', 'https://globalnews.ca/feed/']),
    '600': ('es', ['https://www.ultimahora.com/rss', 'https://www.lanacion.com.py/arc/outboundfeeds/rss/?outputType=xml', 'https://www.abc.com.py/arc/outboundfeeds/rss/?outputType=xml']),
    '068': ('es', ['https://la-razon.com/feed/', 'https://www.opinion.com.bo/rss/']),
    '218': ('es', ['https://www.eluniverso.com/arc/outboundfeeds/rss/?outputType=xml', 'https://www.primicias.ec/feed/']),
    '862': ('es', ['https://efectococuyo.com/feed/', 'https://talcualdigital.com/feed/']),
    '858': ('es', ['https://www.montevideo.com.uy/anxml.aspx?58', 'https://ladiaria.com.uy/feeds/articulos/', 'https://www.elobservador.com.uy/rss/pages/home.xml']),
}

# medios internacionales que publican en cada idioma (además de los locales de arriba)
MUNDO = {
    'es': ['https://feeds.bbci.co.uk/mundo/rss.xml', 'https://rss.dw.com/rdf/rss-sp-all', 'https://www.france24.com/es/rss'],
    'en': ['https://feeds.bbci.co.uk/news/world/rss.xml', 'https://rss.dw.com/rdf/rss-en-all', 'https://www.france24.com/en/rss'],
    'pt': ['https://feeds.bbci.co.uk/portuguese/rss.xml', 'https://rss.dw.com/rdf/rss-br-all'],
    'fr': ['https://www.france24.com/fr/rss', 'https://feeds.bbci.co.uk/afrique/rss.xml'],
    'de': ['https://rss.dw.com/rdf/rss-de-all', 'https://www.tagesschau.de/ausland/index~rss2.xml'],
    'it': ['https://www.ansa.it/sito/notizie/mondo/mondo_rss.xml'],
    'ru': ['https://feeds.bbci.co.uk/russian/rss.xml', 'https://rss.dw.com/rdf/rss-ru-all'],
    'zh': ['https://feeds.bbci.co.uk/zhongwen/simp/rss.xml', 'https://rss.dw.com/rdf/rss-chi-all'],
    'ja': ['https://www.asahi.com/rss/asahi/international.rdf'],
    'ar': ['https://feeds.bbci.co.uk/arabic/rss.xml', 'https://rss.dw.com/rdf/rss-ar-all'],
    'hi': ['https://feeds.bbci.co.uk/hindi/rss.xml'],
}

# notas de relleno que no queremos como noticia destacada
RELLENO = ('clima', 'pronóstico', 'horóscopo', 'quiniela', 'lotería', '/estados-unidos/', 'horoscopo', 'previsão do tempo', 'loteria')

def parse(data, limit=5, stamps=False):
    items = []
    for node in ET.fromstring(data).iter():
        if node.tag.split('}')[-1] not in ('item', 'entry'):
            continue
        f = {}
        for child in node:
            tag = child.tag.split('}')[-1]
            f.setdefault(tag, (child.text or child.get('href') or '').strip())
        title, url = html.unescape(f.get('title', '')), f.get('link', '')
        if not title or not url.startswith(('https://', 'http://')):
            continue
        if any(p in (title + ' ' + url).lower() for p in RELLENO):
            continue
        raw = f.get('pubDate') or f.get('published') or f.get('updated') or f.get('date') or ''
        try:
            d = parsedate_to_datetime(raw)
        except (ValueError, TypeError):
            try:
                d = dt.datetime.fromisoformat(raw.replace('Z', '+00:00'))
            except ValueError:
                d = None
        item = [d.strftime('%d/%m') if d else '', title, url]
        if stamps:
            if d and d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            item.append(d.timestamp() if d else 0)
        items.append(item)
    return items[:limit]

def bajar(url, cache={}):
    if url not in cache:
        req = urllib.request.Request(url, headers={'User-Agent': 'TERRAQIA news reader'})
        cache[url] = urllib.request.urlopen(req, timeout=30).read()
    return cache[url]

# todos los titulares recientes, agrupados por idioma: la app busca en ellos el nombre del país
def pool(anterior):
    res = {}
    viejo = dt.datetime.now(dt.timezone.utc).timestamp() - 5 * 86400
    for lang, mundo in MUNDO.items():
        urls = [u for l, us in FEEDS.values() if l == lang for u in us] + mundo
        vistos, items = set(), []
        for url in urls:
            try:
                for it in parse(bajar(url), 40, True):
                    if it[2] not in vistos and (not it[3] or it[3] > viejo):
                        vistos.add(it[2])
                        items.append(it)
            except Exception as e:
                print('FALLO', lang, url, e)
        items.sort(key=lambda x: x[3], reverse=True)
        res[lang] = [x[:3] for x in items[:400]] or anterior.get(lang, [])
        print(lang, len(res[lang]), 'titulares')
    return res

# --- traducción automática al español (solo titulares de países sin medios en español)
INDICE = 'https://raw.githubusercontent.com/argosopentech/argospm-index/main/index.json'
cargados = {}

def paso(desde, hacia, indice):
    if (desde, hacia) not in cargados:
        import ctranslate2, sentencepiece
        m = next(p for p in indice if p['from_code'] == desde and p['to_code'] == hacia)
        destino = f'/tmp/modelos/{desde}_{hacia}'
        zipfile.ZipFile(io.BytesIO(bajar(m['links'][0]))).extractall(destino)
        base = next(pathlib.Path(destino).rglob('metadata.json')).parent
        sp = sentencepiece.SentencePieceProcessor(model_file=str(base / 'sentencepiece.model'))
        tr = ctranslate2.Translator(str(base / 'model'))
        prefijo = json.loads((base / 'metadata.json').read_text()).get('target_prefix', '')
        def traducir_uno(texto):
            extra = {'target_prefix': [[prefijo]]} if prefijo else {}
            piezas = tr.translate_batch([sp.encode(texto, out_type=str)], beam_size=4, **extra)[0].hypotheses[0]
            return ''.join(p for p in piezas if p != prefijo).replace('▁', ' ').strip()
        cargados[desde, hacia] = traducir_uno
    return cargados[desde, hacia]

def traducir(texto, desde, indice):
    if any(p['from_code'] == desde and p['to_code'] == 'es' for p in indice):
        return paso(desde, 'es', indice)(texto)
    return paso('en', 'es', indice)(paso(desde, 'en', indice)(texto))

def preparar():
    try:
        import ctranslate2, sentencepiece
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'ctranslate2', 'sentencepiece'], check=True)
        # lo recién instalado no se ve hasta agregar la carpeta a la búsqueda de Python
        site.addsitedir(site.getusersitepackages())
        importlib.invalidate_caches()
        import ctranslate2, sentencepiece
    return json.loads(bajar(INDICE))

def traducciones(out, anterior):
    indice = None
    out.pop('_error', None)
    for code, (lang, _) in FEEDS.items():
        if lang == 'es' or code not in out:
            continue
        # lo ya traducido no se vuelve a traducir
        hechas = {x[2]: x[1] for x in anterior.get(code, {}).get('es', [])}
        es = []
        for fecha, titulo, url in out[code]['items']:
            try:
                if url not in hechas:
                    if indice is None:
                        indice = preparar()
                    hechas[url] = traducir(titulo, lang, indice)
                es.append([fecha, hechas[url], url])
            except Exception as e:
                print('SIN TRADUCIR', code, lang, e)
                out['_error'] = f'{code} {lang}: {type(e).__name__}: {e}'[:300]
        out[code]['es'] = es
        print('Traducidos', code, len(es))

def main():
    try:
        with open('news.json', encoding='utf-8') as f:
            out = json.load(f)
    except (OSError, ValueError):
        out = {}
    ok = 0
    anterior = json.loads(json.dumps(out))
    for code, (lang, urls) in FEEDS.items():
        for url in urls:
            try:
                items = parse(bajar(url))
                if not items:
                    raise ValueError('sin titulares')
                out[code] = {'lang': lang, 'items': items}
                ok += 1
                print('OK', code, url)
                break
            except Exception as e:
                print('FALLO', code, url, e)
    if not ok:
        raise SystemExit('No se pudo leer ninguna fuente')
    out['_pool'] = pool(out.get('_pool', {}))
    try:
        traducciones(out, anterior)
    except Exception as e:
        print('La traducción falló; las noticias se publican igual:', e)
        out['_error'] = f'{type(e).__name__}: {e}'[:300]
    # noticias de todos los países (GDELT); si falla, se publica lo demás igual
    out.pop('_error_mundo', None)
    try:
        import mundo
        mundo.actualizar(out, preparar, traducir)
    except Exception as e:
        print('Mundo falló:', e)
        out['_error_mundo'] = f'{type(e).__name__}: {e}'[:300]
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))

if __name__ == '__main__':
    main()
