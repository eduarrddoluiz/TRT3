"""Gera o índice da aba Resumos, os arquivos do Anki e o controle de cobertura.
Uso: python3 ferramentas/resumos.py
Lê resumos/tNNN.json (um tópico do Anexo II do Edital 01/2022 por arquivo) e escreve:
 - resumos/index.json (lista lida pelo app)
 - anki/TRT3-<matéria>.txt (cartões para importar no Anki, separados por tabulação)
 - resumos/COBERTURA.md (tópico a tópico)
 - o quadro entre os marcadores <!-- resumos:inicio --> e <!-- resumos:fim --> do README
Tópicos gêmeos (Lei 8.112, 9.784 e 8.429 em Direito Administrativo e em Legislação) usam o mesmo
material: o campo "g" do arquivo lista o gêmeo, que conta como coberto sem duplicar cartões."""
import json, os, glob, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ed = json.load(open(os.path.join(R, 'questoes/edital.json'), encoding='utf-8'))
ORD = ['Língua Portuguesa','Noções de Informática','Noções de Direito Constitucional','Noções de Direito Administrativo','Legislação','Noções de Direito do Trabalho','Noções de Direito Processual do Trabalho']
AB = dict(zip(ORD, ['Português','Informática','Constitucional','Administrativo','Legislação','D. Trabalho','P. Trabalho']))
SL = dict(zip(ORD, ['portugues','informatica','constitucional','administrativo','legislacao','trabalho','processo-trabalho']))
arqs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(R, 'resumos/t[0-9][0-9][0-9].json')))
res, via = {}, {}
for f in arqs:
    d = json.load(open(os.path.join(R, 'resumos', f), encoding='utf-8'))
    assert d['t'] + '.json' == f, f
    assert d.get('resumo') and d.get('mapa') and d.get('cards'), f
    res[d['t']] = d
    for g in d.get('g', []):
        via[g] = d['t']
json.dump({'arquivos': arqs}, open(os.path.join(R, 'resumos/index.json'), 'w', encoding='utf-8'), ensure_ascii=False)
os.makedirs(os.path.join(R, 'anki'), exist_ok=True)
cl = lambda s: re.sub(r'[\t\r\n]+', ' ', s)
ncards = {}
for m in ORD:
    L = ['#separator:tab', '#html:false', '#tags column:3']
    for x in ed:
        if x['m'] == m and x['id'] in res:
            for fr, vs in res[x['id']]['cards']:
                L.append(cl(fr) + '\t' + cl(vs) + '\tTRT3::' + AB[m].replace(' ', '_') + '::' + x['id'])
    ncards[m] = len(L) - 3
    p = os.path.join(R, 'anki', 'TRT3-' + SL[m] + '.txt')
    if ncards[m]:
        open(p, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    elif os.path.exists(p):
        os.remove(p)
lin = ['# Cobertura dos resumos, mapas mentais e flashcards', '',
       'Gerado por `ferramentas/resumos.py`. R = resumo esquematizado, M = mapa mental, F = flashcards (número de cartões). "Gêmeo" = tópico da mesma lei em outra matéria, que usa o mesmo material.', '']
tab = ['| Matéria | Tópicos | Com material | Faltam | Cartões |', '|---|---|---|---|---|']
tt = tc = tk = 0
for m in ORD:
    ts = [x for x in ed if x['m'] == m]
    feitos = [x for x in ts if x['id'] in res or x['id'] in via]
    tt += len(ts); tc += len(feitos); tk += ncards[m]
    tab.append('| %s | %d | %d | %d | %d |' % (AB[m], len(ts), len(feitos), len(ts) - len(feitos), ncards[m]))
    lin += ['## ' + m, '', '| Tópico | Assunto | R | M | F | Publicado |', '|---|---|---|---|---|---|']
    for x in ts:
        if x['id'] in res:
            d = res[x['id']]
            lin.append('| %s | %s | ✔ | ✔ | %d | %s |' % (x['id'], x['s'], len(d['cards']), d.get('criado', '')))
        elif x['id'] in via:
            lin.append('| %s | %s | gêmeo de %s | | | |' % (x['id'], x['s'], via[x['id']]))
        else:
            lin.append('| %s | %s | | | | |' % (x['id'], x['s']))
    lin.append('')
tab.append('| **Total** | **%d** | **%d** | **%d** | **%d** |' % (tt, tc, tt - tc, tk))
open(os.path.join(R, 'resumos/COBERTURA.md'), 'w', encoding='utf-8').write('\n'.join(lin))
rd = open(os.path.join(R, 'README.md'), encoding='utf-8').read()
bloco = '<!-- resumos:inicio -->\n' + '\n'.join(tab) + '\n<!-- resumos:fim -->'
if '<!-- resumos:inicio -->' in rd:
    rd = re.sub(r'<!-- resumos:inicio -->.*?<!-- resumos:fim -->', lambda _: bloco, rd, flags=re.S)
    open(os.path.join(R, 'README.md'), 'w', encoding='utf-8').write(rd)
print('\n'.join(tab))
