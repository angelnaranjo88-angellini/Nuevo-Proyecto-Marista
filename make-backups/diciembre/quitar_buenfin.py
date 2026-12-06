#!/usr/bin/env python3
import json, copy, difflib, re
def idx(b):
    d={}
    def w(m):
        for x in m:
            d[x['id']]=x
            for r in x.get('routes',[]): w(r.get('flow',[]))
            for e in x.get('onerror') or []: w([e])
    w(b['flow']); return d

def quitar(sp, titulo, cierre):
    i = sp.find(titulo); assert i > 0, titulo
    i = sp.rfind("═══", 0, i); i = sp.rfind("\n", 0, i) + 1          # linea ═══ de apertura
    j = sp.find(cierre); assert j > i, cierre
    j = sp.find("\n", sp.find("═══", j)) + 1                          # tras la ═══ de cierre
    while sp[j:j+1] == "\n" and sp[i-2:i] == "\n\n": j += 1           # la linea en blanco que agregue al insertar
    return sp[:i] + sp[j:], sp[i:j]

for tag, livef, outf, mid, titulo, cierre in (
  ("COSMETICOS","5587862_dic06_live.json","5587862_sin_buenfin.json",12,"🔴 PROMOCIÓN BUEN FIN","FIN DEL BLOQUE DE PROMOCIÓN BUEN FIN"),
  ("CITAS","5645150_dic06_live.json","5645150_sin_buenfin.json",3,"🔴 PROMOCIONES BUEN FIN","FIN DEL BLOQUE DE PROMOCIONES BUEN FIN")):
    live=json.load(open(livef,encoding='utf-8')); out=copy.deepcopy(live)
    I=idx(out); sp=I[mid]['mapper']['systemPrompt']
    nuevo, quitado = quitar(sp, titulo, cierre)
    I[mid]['mapper']['systemPrompt']=nuevo
    json.dump(out,open(outf,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    d=[l for l in difflib.unified_diff(sp.split('\n'),nuevo.split('\n'),lineterm='',n=0)]
    adds=[l for l in d if l.startswith('+') and not l.startswith('+++')]
    print(f"===== {tag} =====")
    print(f"  prompt {len(sp)} -> {len(nuevo)} chars  (se quitan {len(quitado)})")
    print(f"  bloques de cambio: {len([l for l in d if l.startswith('@@')])} | lineas agregadas: {len(adds)} (debe ser 0)")
    print(f"  primera linea quitada: {quitado.strip().splitlines()[1][:70]}")
    print(f"  ultima linea quitada : {quitado.strip().splitlines()[-2][:70]}")
    print(f"  menciones de 'buen fin' que quedan: {len(re.findall('buen fin', nuevo, re.I))}")
    for n in re.finditer('buen fin', nuevo, re.I):
        print("     ->", nuevo[max(0,n.start()-80):n.end()+40].replace('\n',' '))
    A,B=idx(live),idx(out)
    sh=lambda x:{k:{a:b for a,b in v.items() if a not in ('routes','onerror')} for k,v in x.items()}
    a,b=sh(A),sh(B)
    print("  modulos modificados:", sorted(k for k in set(a)&set(b) if json.dumps(a[k],sort_keys=True,ensure_ascii=False)!=json.dumps(b[k],sort_keys=True,ensure_ascii=False)))
    s=json.dumps(out); print("  webhook:", sorted(set(re.findall('"__IMTHOOK__":\\s*(\\d+)',s))), "| scheduling:", json.dumps(out.get('scheduling')))
    print("  union donde estaba el bloque:")
    k=nuevo.find(quitado[-80:]) if False else i if False else None
    pos=len(sp[:sp.find(quitado)])
    print("    ...", repr(nuevo[pos-60:pos+60]))
