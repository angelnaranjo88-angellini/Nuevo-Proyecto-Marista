"""Corrige el mensaje del módulo 12: ifempty() de Make solo acepta 2 argumentos.
Con 4 argumentos devolvía 502.text (vacío en fotos) y el agente nunca veía la foto."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
b = json.load(open(src))
def walk(fl):
    for m in fl:
        yield m
        for r in m.get('routes', []) or []:
            yield from walk(r['flow'])
m = [x for x in walk(b['flow']) if x['id'] == 12][0]
ctx, old = m['mapper']['message'].split(']\n', 1)
assert old.startswith('{{ifempty(1.messages[].text.body; 502.text; if(501.result; ')
foto = ('"[EL CLIENTE MANDÓ UNA FOTO. Esto es lo que se ve en ella: " + 501.result + "]" + '
        'if(1.messages[].image.caption; " Junto con la foto escribió: " + 1.messages[].image.caption; "")')
doc = ('"[El cliente mandó un DOCUMENTO o PDF (" + 1.messages[].document.filename + ") que no puedes abrir. '
       'Si por la conversación parece su comprobante de pago, pídele con amabilidad una CAPTURA DE PANTALLA del comprobante. '
       'Si no, pídele que te escriba qué necesita.]"')
otro = ('"[El cliente mandó un archivo que no puedes leer (un video, un sticker o una ubicación). '
        'Pídele con amabilidad que te escriba o te mande un audio diciendo qué necesita.]"')
assert foto in old and doc in old and otro in old
new = ('{{ifempty(1.messages[].text.body; ifempty(502.text; if(501.result; ' + foto + '; '
       'if(1.messages[].type = "document"; ' + doc + '; ' + otro + '))))}}')
m['mapper']['message'] = ctx + ']\n' + new
json.dump(b, open(dst, 'w'), ensure_ascii=False)
print(new)
