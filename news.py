# Lee los RSS de cada país y guarda los titulares en news.json
import json, html, urllib.request, datetime as dt
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

# código de país: (idioma, fuentes en orden de preferencia)
FEEDS = {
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

# notas de relleno que no queremos como noticia destacada
RELLENO = ('clima', 'pronóstico', 'horóscopo', 'quiniela', 'lotería', '/estados-unidos/', 'horoscopo', 'previsão do tempo', 'loteria')

def parse(data):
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
        items.append([d.strftime('%d/%m') if d else '', title, url])
    return items[:5]

def main():
    try:
        with open('news.json', encoding='utf-8') as f:
            out = json.load(f)
    except (OSError, ValueError):
        out = {}
    ok = 0
    for code, (lang, urls) in FEEDS.items():
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'TERRAQIA news reader'})
                items = parse(urllib.request.urlopen(req, timeout=30).read())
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
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
