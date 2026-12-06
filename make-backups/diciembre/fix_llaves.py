"""Corrige asunto (530) y pago_estado (531): quedaron con { } sencillas en vez de {{ }}."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
b = json.load(open(src))
def walk(fl):
    for m in fl:
        yield m
        for r in m.get('routes', []) or []: yield from walk(r['flow'])
M = {m['id']: m for m in walk(b['flow'])}
def fix(s):
    assert s.startswith('{if(') and ')))}' in s, s[:40]
    return '{' + s.replace(')))}', ')))}}', 1)
M[530]['mapper']['subject'] = fix(M[530]['mapper']['subject'])
M[531]['mapper']['data']['pago_estado'] = fix(M[531]['mapper']['data']['pago_estado'])
# ninguna otra fórmula con llave sencilla
txt = json.dumps(b, ensure_ascii=False)
json.dump(b, open(dst, 'w'), ensure_ascii=False)
print(M[530]['mapper']['subject']); print(M[531]['mapper']['data']['pago_estado'])
