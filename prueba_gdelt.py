# Prueba: compara titulares de GDELT con los actuales. No modifica la app.
import json, time, datetime as dt, urllib.request, urllib.parse

PAISES = [
    ('032','Argentina','argentina','spanish'), ('076','Brasil','brazil','portuguese'),
    ('484','México','mexico','spanish'), ('152','Chile','chile','spanish'),
    ('710','Sudáfrica','southafrica','english'), ('724','España','spain','spanish'),
    ('840','Estados Unidos','unitedstates','english'), ('170','Colombia','colombia','spanish'),
    ('604','Perú','peru','spanish'), ('826','Reino Unido','unitedkingdom','english'),
    ('250','Francia','france','french'), ('276','Alemania','germany','german'),
    ('380','Italia','italy','italian'), ('392','Japón','japan','japanese'),
    ('124','Canadá','canada','english'), ('600','Paraguay','paraguay','spanish'),
    ('068','Bolivia','bolivia','spanish'), ('218','Ecuador','ecuador','spanish'),
    ('862','Venezuela','venezuela','spanish'), ('858','Uruguay','uruguay','spanish'),
]

def buscar(pais, idioma):
    q = urllib.parse.urlencode({
        'query': f'sourcecountry:{pais} sourcelang:{idioma}', 'mode': 'artlist',
        'format': 'json', 'maxrecords': 50, 'timespan': '1d', 'sort': 'hybridrel'})
    req = urllib.request.Request('https://api.gdeltproject.org/api/v2/doc/doc?' + q,
                                 headers={'User-Agent': 'TERRAQIA news test'})
    texto = urllib.request.urlopen(req, timeout=60).read().decode('utf-8', 'replace')
    try:
        return json.loads(texto, strict=False).get('articles', [])
    except ValueError:
        raise ValueError('respuesta no válida: ' + texto[:120])

def elegir(articulos):
    salida, titulos, medios = [], set(), set()
    for a in articulos:
        t, u, m = (a.get('title') or '').strip(), a.get('url', ''), a.get('domain', '')
        if not t or not u.startswith('http') or t.lower() in titulos or m in medios:
            continue
        titulos.add(t.lower()); medios.add(m)
        salida.append((t, u, m))
        if len(salida) == 5:
            break
    return salida

def limpio(t):
    return t.replace('[', '(').replace(']', ')').replace('\n', ' ')

def main():
    try:
        with open('news.json', encoding='utf-8') as f:
            actual = json.load(f)
    except (OSError, ValueError):
        actual = {}
    informe, ok = [], 0
    for codigo, nombre, pais, idioma in PAISES:
        items, error = [], ''
        for intento in range(3):
            time.sleep(8 * (intento + 1))
            try:
                items, error = elegir(buscar(pais, idioma)), ''
                break
            except Exception as e:
                error = str(e)[:150]
        print(nombre, len(items), error)
        informe.append(f'\n## {nombre}\n\n**GDELT**\n')
        if items:
            ok += 1
            informe += [f'- [{limpio(t)}]({u}) ({m})' for t, u, m in items]
        else:
            informe.append(f'- Sin resultados. {error}')
        informe.append('\n**Actual**\n')
        informe += [f'- [{limpio(x[1])}]({x[2]})' for x in actual.get(codigo, {}).get('items', [])] or ['- Sin datos']
    cabecera = (f'# Prueba GDELT\n\n{dt.datetime.now(dt.timezone.utc):%d/%m/%Y %H:%M} UTC. '
                f'Países con resultados: {ok} de {len(PAISES)}.\n\n'
                'Fuente: [GDELT Project](https://www.gdeltproject.org/)')
    with open('prueba-gdelt.md', 'w', encoding='utf-8') as f:
        f.write(cabecera + '\n' + '\n'.join(informe) + '\n')

if __name__ == '__main__':
    main()
