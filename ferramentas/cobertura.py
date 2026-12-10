# Mapa de cobertura do banco de questões por tópico, subitem e nível (fácil, média, difícil).
# Uso: python3 ferramentas/cobertura.py "<lote e data>"  (rodar na raiz do repositório)
# Saídas: questoes/COBERTURA.md, questoes/cobertura.json e ferramentas/cobertura.xlsx (base da planilha
# "EDITAL TRT — Cobertura do app" no Google Drive).
# A classificação por subitem é automática: procura palavras-chave (ferramentas/subitens.py) no enunciado, na alternativa
# certa e na base legal de cada questão do tópico. Pode errar para mais ou para menos; serve de controle, não de prova.
import json, sys, re, collections, os
sys.path.insert(0, os.path.dirname(__file__))
from subitens import S, norm

R = 'questoes/'
NIV = {1: 'Fácil', 2: 'Média', 3: 'Difícil'}
TWIN = {'t074': ['t084'], 't075': ['t085'], 't076': ['t086'], 't077': ['t087'], 't078': ['t088'], 't079': ['t089', 't091']}
# linha da aba "Edital verticalizado" da planilha EDITAL TRT que corresponde a cada tópico do app
def linha(t):
    n = int(t[1:])
    esp = {'t015': '19 e 20', 't016': '21', 't017': '21', 't065': '69 e 70', 't066': '71 e 72', 't067': '73', 't068': '74',
           't069': '75', 't070': '75', 't071': '75', 't090': '—', 't091': '94', 't092': '95', 't093': '96', 't094': '97',
           't095': '98', 't096': '99 e 100'}
    return esp.get(t, str(n + 4))

def carregar():
    Q = []
    for f in json.load(open(R + 'bancos/index.json'))['arquivos']:
        for q in json.load(open(R + 'bancos/' + f)):
            Q.append(q)
    return Q

COMBOS = {'Apenas I.', 'Apenas II.', 'Apenas III.', 'Apenas I e II.', 'Apenas I e III.', 'Apenas II e III.', 'I, II e III.'}

def texto(q):
    # a resposta das questões de afirmativas ("Apenas I e III.") não diz nada sobre o assunto e fica de fora
    a = q.get('a', [])
    ok = a[q['g']] if len(a) > 2 and a[q['g']] not in COMBOS else ''
    b = re.split(r'Texto conferido|A parte doutrin', q.get('b', '') or '')[0]
    return norm(' '.join([q.get('e', ''), ok, b]))

def main(rotulo):
    E = json.load(open(R + 'edital.json'))
    Q = carregar()
    por_t = collections.defaultdict(list)
    for q in Q: por_t[q['t']].append(q)
    sub_hits = {}
    sem_sub = 0
    for t in [e['id'] for e in E]:
        for q in por_t[t]:
            tx = texto(q); achou = False
            for k, (lab, rx) in enumerate(S[t]):
                if rx.search(tx):
                    sub_hits.setdefault((t, k), []).append(q); achou = True
            if not achou: sem_sub += 1
    topicos, subitens = [], []
    for e in E:
        t = e['id']; qs = por_t[t]
        niv = collections.Counter(q['n'] for q in qs)
        gem = TWIN.get(t, [])
        qs_gem = [q for g in gem for q in por_t[g]]
        subs = []
        for k, (lab, _) in enumerate(S[t]):
            own = sub_hits.get((t, k), [])
            via = [q for g in gem for kk, (lab2, _) in enumerate(S[g]) if lab2 == lab for q in sub_hits.get((g, kk), [])]
            if own: sit = 'Com questão'
            elif via: sit = 'Via tópico gêmeo'
            else: sit = 'Sem questão'
            nv = collections.Counter(q['n'] for q in own)
            subs.append(dict(t=t, m=e['m'], a=e['a'], s=e['s'], sub=lab, n=len(own), f=nv[1], md=nv[2], d=nv[3],
                             sit=sit, ex=', '.join(q['id'] for q in (own or via)[:3])))
        faltam_niv = [NIV[n] for n in (1, 2, 3) if not niv[n]]
        sem = [s['sub'] for s in subs if s['sit'] == 'Sem questão']
        if faltam_niv or sem:
            sit = 'Incompleto'
        else:
            sit = 'Completo'
        obs = ''
        if gem: obs = 'Lei 8.112 em Dir. Administrativo; o app também mostra as questões de ' + ' e '.join(gem) + ' (Legislação).'
        topicos.append(dict(t=t, linha=linha(t), m=e['m'], a=e['a'], s=e['s'], n=len(qs), f=niv[1], md=niv[2], d=niv[3],
                            nsub=len(subs), csub=len(subs) - len(sem), faltam_niv=', '.join(faltam_niv) or '—',
                            sem_sub='; '.join(sem) or '—', sit=sit, obs=obs, gem=len(qs_gem)))
        subitens.extend(subs)
    resumo = collections.OrderedDict()
    for tp in topicos:
        r = resumo.setdefault(tp['m'], dict(top=0, q=0, f=0, md=0, d=0, comp=0, nsub=0, csub=0))
        r['top'] += 1; r['q'] += tp['n']; r['f'] += tp['f']; r['md'] += tp['md']; r['d'] += tp['d']
        r['comp'] += tp['sit'] == 'Completo'; r['nsub'] += tp['nsub']; r['csub'] += tp['csub']
    json.dump(dict(rotulo=rotulo, total=len(Q), sem_subitem=sem_sub, resumo=resumo, topicos=topicos, subitens=subitens),
              open(R + 'cobertura.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    escrever_md(rotulo, Q, sem_sub, resumo, topicos, subitens)
    escrever_xlsx(rotulo, len(Q), sem_sub, resumo, topicos, subitens)
    tot_sub = sum(r['nsub'] for r in resumo.values()); cob = sum(r['csub'] for r in resumo.values())
    print(len(Q), 'questões;', sum(tp['sit'] == 'Completo' for tp in topicos), 'de', len(topicos), 'tópicos completos;',
          cob, 'de', tot_sub, 'subitens com questão (próprias);', sem_sub, 'questões sem subitem identificado')

def escrever_md(rotulo, Q, sem_sub, resumo, topicos, subitens):
    L = []
    L.append('# Mapa de cobertura do banco de questões (Anexo II do Edital 01/2022, TRT3)\n')
    L.append(f'Gerado em {rotulo} por `ferramentas/cobertura.py`, a partir de `edital.json` (172 tópicos), de `ferramentas/subitens.py` '
             f'(divisão de cada tópico em {len(subitens)} subitens, pelos institutos que o Anexo II lista) e de `bancos/*.json` ({len(Q)} questões). '
             'A planilha **EDITAL TRT — Cobertura do app**, no Google Drive (pasta TRT MG), traz os mesmos números.\n')
    L.append('**Como ler.** Um tópico está *completo* quando tem questões dos três níveis (fácil, média e difícil) e todos os seus subitens têm '
             'pelo menos uma questão. A ligação entre questão e subitem é automática, por palavras-chave no enunciado, na alternativa certa e na '
             f'base legal; ela pode errar, e {sem_sub} questões não casaram com nenhum subitem (contam no tópico, não no subitem). '
             'Os níveis seguem o critério: **fácil** = um fato direto da lei ou da definição; **média** = aplicar a regra a um caso ou distinguir '
             'conceitos próximos; **difícil** = combinar regras, exceções e números, ou três afirmativas que exigem domínio do tópico inteiro.\n')
    L.append('## Resumo por matéria\n')
    L.append('| Matéria | Tópicos | Completos | Questões | Fáceis | Médias | Difíceis | Subitens com questão |')
    L.append('|---|---:|---:|---:|---:|---:|---:|---:|')
    for m, r in resumo.items():
        L.append(f"| {m} | {r['top']} | {r['comp']} | {r['q']} | {r['f']} | {r['md']} | {r['d']} | {r['csub']} de {r['nsub']} |")
    T = {k: sum(r[k] for r in resumo.values()) for k in ('top', 'comp', 'q', 'f', 'md', 'd', 'csub', 'nsub')}
    L.append(f"| **Total** | **{T['top']}** | **{T['comp']}** | **{T['q']}** | **{T['f']}** | **{T['md']}** | **{T['d']}** | **{T['csub']} de {T['nsub']}** |\n")
    inc = [tp for tp in topicos if tp['sit'] != 'Completo']
    L.append('## O que ainda falta\n')
    if not inc:
        L.append('- Nenhum tópico incompleto: todos têm os três níveis e todos os subitens com pelo menos uma questão.\n')
    for tp in inc:
        L.append(f"- {tp['t']} ({tp['s']}): níveis que faltam: {tp['faltam_niv']}; subitens sem questão: {tp['sem_sub']}.")
    L.append('- Os tópicos t074 a t079 (Lei 8.112 em Direito Administrativo) têm questões próprias desde o lote 7, e o app também mostra as '
             'questões dos tópicos gêmeos de Legislação; subitens marcados como “via tópico gêmeo” só têm questão do lado de Legislação.\n')
    L.append('## Tópico por tópico\n')
    atual = None
    for tp in topicos:
        if tp['m'] != atual:
            atual = tp['m']
            L.append(f'\n### {atual}\n')
            L.append('| Tópico | Assunto | Subtópico | Questões | Fáceis | Médias | Difíceis | Subitens com questão | Situação |')
            L.append('|---|---|---|---:|---:|---:|---:|---:|---|')
        L.append(f"| {tp['t']} | {tp['a']} | {tp['s']} | {tp['n']} | {tp['f']} | {tp['md']} | {tp['d']} | {tp['csub']} de {tp['nsub']} | {tp['sit']} |")
    L.append('\n## Subitens\n')
    atual = None
    for s in subitens:
        if s['m'] != atual:
            atual = s['m']
            L.append(f'\n### {atual}\n')
            L.append('| Tópico | Subitem | Questões | Fáceis | Médias | Difíceis | Situação | Exemplos |')
            L.append('|---|---|---:|---:|---:|---:|---|---|')
        L.append(f"| {s['t']} | {s['sub']} | {s['n']} | {s['f']} | {s['md']} | {s['d']} | {s['sit']} | {s['ex']} |")
    open(R + 'COBERTURA.md', 'w', encoding='utf8').write('\n'.join(L) + '\n')

def escrever_xlsx(rotulo, total, sem_sub, resumo, topicos, subitens):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    H = Font(bold=True, color='FFFFFF'); HF = PatternFill('solid', fgColor='1F5C99')
    OK = PatternFill('solid', fgColor='D9EAD3'); NO = PatternFill('solid', fgColor='F4CCCC'); GE = PatternFill('solid', fgColor='FFF2CC')
    def tabela(ws, cab, linhas, larg, sit_col=None):
        ws.append(cab)
        for c in ws[ws.max_row]:
            c.font = H; c.fill = HF; c.alignment = Alignment(wrap_text=True, vertical='center')
        hdr = ws.max_row
        for l in linhas:
            ws.append(l)
            if sit_col is not None:
                v = l[sit_col]
                f = OK if v in ('Completo', 'Com questão') else GE if v == 'Via tópico gêmeo' else NO
                ws.cell(ws.max_row, sit_col + 1).fill = f
        for i, w in enumerate(larg, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = ws.cell(hdr + 1, 1)
        ws.auto_filter.ref = f"A{hdr}:{get_column_letter(len(cab))}{ws.max_row}"
    ws = wb.active; ws.title = 'Cobertura por tópico'
    ws.append([f'Cobertura do app de questões por tópico do edital (base: Anexo II do Edital 01/2022) — atualizado em {rotulo}'])
    ws['A1'].font = Font(bold=True, size=13)
    ws.append([f'{total} questões no app. “Completo” = questões dos 3 níveis e todos os subitens com pelo menos uma questão. A coluna B indica a linha correspondente na aba “Edital verticalizado” da planilha EDITAL TRT.'])
    ws.append([])
    tabela(ws, ['ID no app', 'Linha na EDITAL TRT', 'Disciplina', 'Assunto', 'Tópico (subtópico do app)', 'Questões no app', 'Fáceis', 'Médias',
                'Difíceis', 'Níveis que faltam', 'Subitens', 'Subitens com questão', 'Subitens sem questão', 'Situação', 'Observação'],
           [[tp['t'], tp['linha'], tp['m'], tp['a'], tp['s'], tp['n'], tp['f'], tp['md'], tp['d'], tp['faltam_niv'], tp['nsub'], tp['csub'],
             tp['sem_sub'], tp['sit'], tp['obs']] for tp in topicos],
           [9, 11, 26, 30, 40, 10, 8, 8, 8, 14, 9, 11, 40, 12, 50], sit_col=13)
    ws2 = wb.create_sheet('Cobertura por subitem')
    ws2.append([f'Subitens de cada tópico (divisão feita pelos institutos que o Anexo II lista) — atualizado em {rotulo}'])
    ws2['A1'].font = Font(bold=True, size=13)
    ws2.append([f'Classificação automática por palavras-chave; {sem_sub} questões não casaram com nenhum subitem e contam só no tópico.'])
    ws2.append([])
    tabela(ws2, ['ID no app', 'Disciplina', 'Tópico', 'Subitem', 'Questões', 'Fáceis', 'Médias', 'Difíceis', 'Situação', 'Exemplos de questões'],
           [[s['t'], s['m'], s['s'], s['sub'], s['n'], s['f'], s['md'], s['d'], s['sit'], s['ex']] for s in subitens],
           [9, 26, 38, 60, 10, 8, 8, 8, 16, 34], sit_col=8)
    ws3 = wb.create_sheet('Resumo e lotes')
    ws3.append([f'Resumo por matéria — {rotulo}']); ws3['A1'].font = Font(bold=True, size=13)
    ws3.append([])
    tabela(ws3, ['Matéria', 'Tópicos', 'Tópicos completos', 'Questões', 'Fáceis', 'Médias', 'Difíceis', 'Subitens', 'Subitens com questão'],
           [[m, r['top'], r['comp'], r['q'], r['f'], r['md'], r['d'], r['nsub'], r['csub']] for m, r in resumo.items()],
           [34, 9, 12, 10, 8, 8, 8, 10, 14])
    ws3.append([])
    for l in LOG:
        ws3.append([l])
    wb.save('ferramentas/cobertura.xlsx')

LOG = [
 'Histórico do controle',
 'Lotes 1 a 6 (até 22/11/2026): 1.254 questões; todos os tópicos com questões próprias, exceto t074 a t079 (usavam as de Legislação).',
 'Lote 7 (24/11/2026): 141 questões escritas para as lacunas: 43 subitens sem questão, níveis que faltavam em 99 tópicos e 18 questões próprias para t074 a t079. Código de Ética do TRT3 atualizado para a Resolução GP 434/2026 (oito questões reescritas).',
 'Lote 8 (01/12/2026): 179 questões; segunda questão difícil nos 122 tópicos que só tinham uma e segunda questão em subitens que só tinham uma; mais afirmativas com uma só certa ou com todas certas; 14 adaptações de provas da FGV (TRT16 2022, TRF1 2024, TJAP 2024). Corrigidas pelo texto vigente: DT6-027 (abono do art. 239, § 3º, da CF, EC 135/2024).',
 'Lote 9 (07/12/2026): 111 questões; segunda questão fácil nos 98 tópicos que só tinham uma e segunda média em t074, t075, t084 e t099, de modo que os 172 tópicos têm ao menos duas questões de cada nível; subitens que só tinham uma questão; volta do Certo ou Errado (82 itens, 43 certos e 39 errados); 15 adaptações de provas (FUMARC TRT3 2022, Cebraspe TRT8 2022, FGV TRT13 e TRT16 2022, FGV TRT24 2025 e FGV TRF1 2024); três questões sobre a EC 142/2026 (arts. 15, III-A, 49, V-A, e 103-B, § 4º, I). Corrigida pelo texto vigente: CF2-006 (art. 15 com o inciso III-A, EC 142/2026). Conferência feita nos textos compilados do site do Planalto.',
 'Lote 10 (08/12/2026): 148 questões; terceira questão nos 148 subitens que tinham exatamente duas, no nível que faltava em cada um (73 fáceis, 16 médias e 59 difíceis); Certo ou Errado: 68 itens (41 certos e 27 errados); afirmativas com uma, duas ou três certas; 3 adaptações de provas (FGV TRT24 2025 e FGV TRT13 2022) e as demais originais, na mesma lógica. Selo de conferência em 97 questões (CF, CLT, Código Civil, CPC, Leis 8.112, 9.784, 8.429, 14.133, 8.036, 13.932, 8.213, 14.457, 3.207 e 5.764, LC 146, DL 200, LGPD, IN 41 do TST, Regimento Interno do TRT3, acórdão do Tema 23 do TST e teses dos Temas 592 e 823 do STF); 9 dependem de súmula ou OJ do TST e ficaram sem selo; 42 não têm selo por natureza (Português, Informática e doutrina).',
 'Lote 11 (08/12/2026): 150 questões pelo peso da prova, nas três matérias de maior peso na prova de 2022 (Português 60, Direito do Trabalho 60 e Processo do Trabalho 30); quarta questão em 87 subitens que tinham três e quinta em 21 que tinham quatro, no nível mais fraco de cada um (48 fáceis, 38 médias e 64 difíceis); 87 de múltipla escolha, 27 de afirmativas e 36 de Certo ou Errado (18 certos e 18 errados); 17 adaptações de provas (FUMARC TRT3 2022 e FGV TRT24 2025) e as demais originais, na mesma lógica. Selo de conferência nas 89 questões jurídicas (CF com as ECs 136/2025 e 141/2026, CLT, Código Civil, CPC, Leis 8.036, 8.213, 7.783, 5.889, 12.506, 11.788, 11.770, 15.371, 3.207 e 5.584, Resolução 225/2025 do TST e Temas 497 e 608 do STF); 61 não têm selo por natureza (Português e uma de doutrina). Corrigidas: 9 questões antigas que citavam súmulas do TST canceladas em 30/06/2025 pela Resolução 225/2025 (Súmulas 219, 294, 329, 366, 377, 437 e 444 e item I da 372); nenhum gabarito mudou.',
 'Lote 12 (09/12/2026): 131 questões; quarta questão nos 131 subitens que ainda tinham três (Informática 32, Constitucional 38, Administrativo 37 e Legislação 24), no nível mais fraco de cada um (63 fáceis, 9 médias e 59 difíceis), de modo que todos os 522 subitens passam a ter ao menos quatro questões; 69 de múltipla escolha, 26 de afirmativas e 36 de Certo ou Errado (18 certos e 18 errados); 6 adaptações de provas (FUMARC TRT3 2022, Q23, Q25 e Q30; FGV TRF1 2024, Q42 e Q47; Cebraspe TRT8 2022, Q14) e as demais originais, na mesma lógica. Selo de conferência em 87 questões (CF compilada, já com as ECs 125/2022 e 138/2025, Leis 8.112, 9.784, 8.429, 14.133 com a Lei 15.266/2025, LGPD e 13.146, DL 200, Regimento Interno do TRT3 e Código de Ética de 2026); 44 não têm selo por natureza (Informática, doutrina e uma de jurisprudência do STF). A conferência pegou três pontos antes de publicar: art. 37, XVI, b (EC 138/2025), art. 105, § 1º (EC 125/2022) e art. 79, IV, da Lei 14.133 (Lei 15.266/2025).',
 'Lote 13 (09/12/2026): duas etapas. Etapa 1: alternativas reescritas em 537 questões de múltipla escolha em que a certa era a mais longa (a taxa de certa = mais longa caiu de 55,3% para 20,4%, o acaso com cinco alternativas; 8 mantidas por diferença inerente, como nomes de princípios, institutos, comandos e atalhos); e ADM6-035, ADM8-032 e LEG5-026 corrigidas pelo julgamento das ADIs 7.156 e 7.236 (STF, 1º/7/2026: perda da função pública em todos os vínculos, art. 12, § 1º; prescrição interrompida volta a correr por oito anos, com teto de vinte, art. 23, § 5º). Etapa 2: 71 questões novas, que completam os três níveis dos 66 subitens que ainda tinham lacuna (46 fáceis, 2 médias e 23 difíceis; 47 de múltipla escolha, 11 de afirmativas e 13 de Certo ou Errado, 6 certos e 7 errados), incluídas duas sobre o julgamento das ADIs e uma que repõe a difícil de contas de usuário no Windows; todas originais, na mesma lógica das provas. Selo de conferência em 48 (CF compilada até a EC 142/2026, CLT, Leis 8.112, 9.784, 14.133, 13.303, 4.717, 11.101, 8.429, LGPD e LC 75); 23 sem selo por natureza (Português, Informática, doutrina e jurisprudência do STF).',
 'Lote 14 (10/12/2026), etapa 1: afirmativas I, II e III reequilibradas (166 questões com um item invertido; respostas: 33% uma afirmativa, 50% duas e 17% as três, antes 7%, 86% e 7%); o controle deixa de contar a resposta das afirmativas na busca por palavras-chave, o que revelou dois subitens com nível faltando, completados por CF14-001, LEG14-001 e LEG14-002.',
 'Lote 14 (10/12/2026), etapa 2: palavras absolutas e tamanho das alternativas, sem mudar o conteúdo jurídico. Absolutas (sempre, nunca, só, apenas, exclusivamente e semelhantes): retiradas de 288 alternativas erradas (203 questões) e acrescentadas, quando verdadeiras, a 49 certas; a chance de uma alternativa com absoluta ser a certa passou de 7,0% para 19,0%, perto dos 20% do acaso. Tamanho: 368 questões de múltipla escolha reescritas (certa encurtada ou erradas alongadas; 71 mantidas por padrão inerente, como séries paralelas e listas de termos); a certa passou a ser a 1ª, 2ª, 3ª, 4ª e 5ª mais longa em 20,1%, 20,1%, 20,6%, 20,0% e 19,3% das questões (antes 27,3%, 43,5%, 11,4%, 8,5% e 9,2%). Comentários ajustados onde citavam trechos alterados.',
'Lote 15 (10/12/2026): pista da citação legal. Uma alternativa com “art.”, “lei”, “súmula”, “CF” ou “CLT” era a certa em 29,9% das vezes; 15 certas perderam a citação dispensável e 70 erradas ganharam referência à lei, sem mudar regra nem gabarito. Agora 21,0%, perto dos 20% do acaso.',
'Lote 16 (10/12/2026): dez questões novas para os cinco subitens que tinham só uma questão de cada nível, agora com cinco cada: tempo de serviço na Lei 8.112 (ADM16-001 e 002), revisão do processo disciplinar (LEG16-001 e 002), crimes do Estatuto da Pessoa com Deficiência (LEG16-003 e 004), servidor em mandato eletivo (CF16-001 e 002) e órgãos da Justiça do Trabalho (DPT16-001 e 002).',
'Lote 17 (10/12/2026): dez questões novas da Lei 8.112/1990 para subitens que tinham quatro: férias, direito de petição (incluída a prescrição), deveres, acumulação com cargo em comissão, sindicância e afastamento preventivo, substituição (inclusive a retribuição após trinta dias) e remoção a pedido.',
'Lote 18 (10/12/2026): oito questões novas da Lei 9.784/1999 para subitens que tinham quatro: critérios do art. 2º, direitos e deveres do administrado, impedimento e suspeição, delegação e avocação, decadência do direito de anular, recurso administrativo e agravamento no recurso e na revisão.',
'Lote 19 (10/12/2026): cinco questões novas da LGPD para os três subitens que tinham quatro: hipóteses de tratamento do art. 7º, dados de crianças (art. 14, inclusive a coleta sem consentimento para contatar os pais) e competência exclusiva da ANPD para as sanções (art. 55-K).',
'Lote 20 (10/12/2026): seis questões novas da Lei 8.429/1992 para os subitens de improbidade que tinham quatro: enriquecimento ilícito (art. 9º), lesão ao erário com dolo e perda efetiva (art. 10), rol taxativo e lesividade relevante do art. 11, nepotismo (art. 11, XI), acordo de não persecução civil (art. 17-B) e prescrição de oito anos, com a decisão do STF nas ADIs 7.156 e 7.236 sobre o § 5º do art. 23.',
'Lote 21 (10/12/2026): nove questões novas de Direito do Trabalho para subitens que tinham quatro: transferência (arts. 469 e 470, OJ 113), reversão ao cargo efetivo (art. 468, §§ 1º e 2º), serviço militar (art. 472), dispensa coletiva (art. 477-A e Tema 638 do STF), redução da jornada no aviso (art. 488), aviso proporcional (Lei 12.506/2011), características do contrato e requisitos da justa causa.',
'Lote 22 (10/12/2026): oito questões novas sobre salário (t121), cujos quatro subitens tinham quatro questões: utilidades que não são salário e limites de 25% e 20% (art. 458), comissões e composição do salário (arts. 457 e 466), forma e meios de pagamento (arts. 463 a 465) e descontos (art. 462).',
'Lote 23 (10/12/2026): sete questões novas sobre duração do trabalho para subitens que tinham quatro: deslocamento (art. 58, § 2º), empregados do art. 62, intervalos (arts. 66, 71 e 72), trabalho noturno (art. 73) e compensação e banco de horas (arts. 59 e 59-B).',
'Lote 24 (10/12/2026): oito questões novas para subitens que tinham quatro: férias coletivas e abono (arts. 139 e 143), perda do direito por paralisação (art. 133, III) e dobra parcial (art. 137 e Súmula 81 do TST), irredutibilidade por acordo coletivo (art. 611-A, § 3º), regulamento de empresa (Súmula 51 do TST), revista íntima (Lei 13.271/2016) e dano existencial (arts. 223-B e 223-C).',
'Lote 25 (10/12/2026): oito questões novas para subitens que tinham quatro: telefonistas em horário variável (art. 229), prorrogação dos bancários (art. 225), professores (arts. 318 e 322), competência territorial (art. 651, caput e § 2º) e vigência e prevalência do acordo coletivo (arts. 614, § 3º, e 620).',
'Lote 26 (10/12/2026): nove questões novas para subitens que tinham quatro: greve e lockout (Lei 7.783/1989, arts. 6º, 7º, 9º, 14 e 17), multa de 40% do FGTS e OJ 42 da SDI-1 (Lei 8.036/1990, art. 18), hipóteses de saque (art. 20), prescrição do FGTS (Súmula 362 do TST) e comunicação de acidente do trabalho (Lei 8.213/1991, art. 22).',
'Lote 27 (10/12/2026): sete questões novas para subitens que tinham quatro: grupo econômico e sócio retirante (CLT, arts. 2º e 10-A), garantia do acidentado (Lei 8.213/1991, art. 118, e Súmula 378 do TST), prescrição total e interrupção (CLT, art. 11, §§ 2º e 3º), decadência do inquérito (art. 853 e Súmula 403 do STF) e auxílio-acidente (art. 86).',
'Lote 28 (10/12/2026): seis questões novas para subitens que tinham quatro: art. 7º da Constituição (I a III, XIII a XVII e XVIII a XXI, com a EC 141/2026), dano material e pensão (Código Civil, art. 950) e OJ 42 da SDI-1 do TST.',
'Lote 29 (10/12/2026): onze questões novas de Constituição para subitens que tinham quatro: funções típicas e atípicas (art. 2º), objetivos fundamentais (art. 3º), integração latino-americana (art. 4º), reunião (art. 5º, XVI), requisição e desapropriação (XXIV e XXV), tratados e Tribunal Penal Internacional (§§ 2º a 4º), renda básica familiar (art. 6º), liberdade sindical (art. 8º), perda e reaquisição da nacionalidade (art. 12, §§ 4º e 5º), inelegibilidades (art. 14, § 4º) e coligações (art. 17, § 1º).',
'Lote 30 (10/12/2026): dez questões novas de Constituição para subitens que tinham quatro: eficácia limitada (art. 37, VII) e máxima efetividade, Distrito Federal (art. 32), intervenção por dívida fundada (arts. 34 a 36), art. 37 (princípios, validade do concurso, cargos em comissão, teto e responsabilidade objetiva, com o RE 591.874 e o Tema 940 do STF) e cláusulas pétreas (art. 60, § 4º).',
'Lote 31 (10/12/2026): dez questões novas de Constituição para subitens que tinham quatro: composição da Câmara (art. 45), sustação de ação penal contra parlamentar (art. 53), CPI (art. 58, § 3º), limites ao poder de emenda (art. 60), sanção tácita e promulgação (art. 66), lei delegada (art. 68), início do mandato presidencial em 5 de janeiro (art. 82, EC 111/2021), delegação do art. 84, afastamento do Presidente (art. 86) e presidência do CNJ (art. 103-B).',
'Critério de nível: fácil = um fato direto da lei ou da definição; média = aplicar a regra a um caso ou distinguir conceitos próximos; difícil = combinar regras, exceções e números, ou três afirmativas que exigem o tópico inteiro.',
 'A cada lote: rodar ferramentas/cobertura.py, escrever primeiro para os tópicos e subitens incompletos e atualizar esta planilha.',
]

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'data não informada')
