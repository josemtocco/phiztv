#!/usr/bin/env python3
"""Coletor PhizTV: API pública usada pelo próprio site, sem login ou DRM."""
from __future__ import annotations
import argparse, concurrent.futures as cf, copy, json, logging, os, re, shutil, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API = 'https://edge.phiztv.com/client/v1/'
SITE = 'https://phiztv.com/'
UA = 'Mozilla/5.0'
LOG = logging.getLogger('phiztv')

def now(): return datetime.now(timezone.utc).isoformat()

def save(path, data):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)

def get_json(path, params=None):
    with requests.Session() as s:
        s.headers.update({'User-Agent': UA, 'Referer': SITE})
        s.mount('https://', HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1, status_forcelist=[429,500,502,503,504])))
        r = s.get(API + path, params=params, timeout=(15,45)); r.raise_for_status()
        return r.json()

def paginate(path, params=None):
    """Nunca parar por lote curto: o servidor limita cada resposta a 15 itens."""
    items = {}; page = 1; totals = []; rows = 0
    while True:
        d = get_json(path, {**(params or {}), 'page': page, 'pageSize': 15})
        if not isinstance(d, dict) or not isinstance(d.get('items'), list) or not isinstance(d.get('totalCount'), int):
            raise RuntimeError('Resposta de catálogo inválida: ' + path)
        batch = d['items']; totals.append(d['totalCount'])
        if not batch:
            if len(items) < min(totals): raise RuntimeError('Catálogo terminou antes da contagem informada: ' + path)
            return list(items.values()), {'endpoint': path, 'filtro': params or {}, 'paginas_incluindo_final_vazia': page,
                                         'unicos': len(items), 'totais_informados': sorted(set(totals))}
        added = 0
        for x in batch:
            if not x.get('id'): raise RuntimeError('Item sem identificador')
            key = str(x['id']); added += key not in items; items[key] = x
        if not added: raise RuntimeError('Paginação repetida; coleta interrompida sem apagar a lista')
        rows += len(batch); page += 1
        if page > 10000: raise RuntimeError('Limite de segurança: coleta não declarada completa')

def sidebar_categories():
    r = requests.get(SITE, headers={'User-Agent': UA}, timeout=45); r.raise_for_status()
    soup = BeautifulSoup(r.text, 'html.parser'); chunks = []
    for script in soup.find_all('script'):
        text = script.get_text()
        if text.startswith('self.__next_f.push('):
            try:
                a = json.loads(text[len('self.__next_f.push('):-1])
                if len(a)>1 and isinstance(a[1], str): chunks.append(a[1])
            except (ValueError, TypeError): pass
    text = ''.join(chunks)
    m = re.search(r'"label"\s*:\s*"CATEGORIAS"', text)
    if not m: raise RuntimeError('Categorias do menu não identificadas; preservar estado')
    start = text.rfind('{', 0, m.start())
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(obj.get('items'), list): raise RuntimeError('Menu de categorias inválido')
    return obj['items']

def collect(workers):
    categories = sidebar_categories(); audits = []
    channels, a = paginate('channels'); audits.append(a)
    videos, a = paginate('videos/all'); audits.append(a)
    live, a = paginate('videos/live'); audits.append(a)
    union = {x['id']:x for x in videos + live}
    # Abrir todos os canais e todas as categorias/eventos: a mesma paginação
    # que alimenta Carregar Mais, sem depender da renderização das miniaturas.
    tasks = [('channelId', x['id']) for x in channels]
    for category in categories:
        tasks.append(('categoryId', category['id']))
        tasks.extend(('eventId', x['id']) for x in category.get('subItems', []))
    tasks = list(dict.fromkeys(tasks))
    def scope(t): return paginate('videos/all', {t[0]: t[1]})
    with cf.ThreadPoolExecutor(workers) as ex:
        for batch, audit in ex.map(scope, tasks):
            audits.append(audit)
            for x in batch: union[x['id']] = x
    # A API categories é complementar; o menu contém categorias que essa API omite.
    extra, a = paginate('categories'); audits.append(a)
    cat_ids = {c['id'] for c in categories}
    for c in extra:
        if c['id'] not in cat_ids:
            categories.append({'id':c['id'],'title':c.get('name',c.get('title',c['id'])),'subItems':[]})
            batch,a = paginate('videos/all',{'categoryId':c['id']});audits.append(a)
            for x in batch: union[x['id']] = x
    return {'coletado_em':now(),'channels':channels,'videos':list(union.values()),
            'sidebar_categories':categories,'paginacao':audits,'coleta_completa':True}

def urls_of(d):
    p = d.get('playerConfig') or {}
    if p.get('hasDRM') or d.get('isPremium') or (d.get('payToViewConfig') or {}).get('isLocked') or (d.get('geoBlockConfig') or {}).get('isGeoBlocked'):
        return []
    entries = sorted(p.get('playbackUrls') or [], key=lambda x:x.get('priority',99))
    urls = [x.get('file') for x in entries] + [p.get('castUrl')]
    return list(dict.fromkeys(u for u in urls if isinstance(u,str) and urlsplit(u).scheme in ('http','https') and '.m3u8' in urlsplit(u).path.lower()))

def probe(url, seconds=8):
    """Decodificar vídeo (e áudio, quando presente), não apenas consultar HTTP."""
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise RuntimeError('FFmpeg/FFprobe são obrigatórios para testar reprodução')
    headers = ['-user_agent', UA, '-referer', SITE, '-rw_timeout','15000000']
    codecs = []
    try:
        fp = subprocess.run(['ffprobe','-v','error',*headers,'-show_streams','-of','json',url],capture_output=True,text=True,timeout=25)
        if fp.returncode == 0:
            codecs = [{k:s.get(k) for k in ('codec_type','codec_name','width','height')} for s in json.loads(fp.stdout).get('streams',[])]
    except (subprocess.TimeoutExpired,ValueError): pass
    cmd = ['ffmpeg','-hide_banner','-nostdin','-loglevel','error',*headers,'-i',url,
           '-t',str(seconds),'-map','0:v:0','-map','0:a:0?','-threads','1','-f','null','-','-progress','pipe:1']
    started = time.monotonic()
    try:
        p = subprocess.run(cmd,capture_output=True,text=True,timeout=seconds+45)
        frames = max([int(x.split('=')[1]) for x in p.stdout.splitlines() if x.startswith('frame=')],default=0)
        success = p.returncode == 0 and frames>0 and 'progress=end' in p.stdout
        error = p.stderr[-2500:]
        # 403/rede não são prova de inatividade. 404/410 são falhas definitivas
        # somente se todas as alternativas do mesmo canal falharem assim.
        status = 'tocando' if success else ('inativo' if re.search(r'(?:returned|HTTP error)\s+(?:404|410)',error) else 'inconclusivo')
        return {'url':url,'status':status,'frames':frames,'returncode':p.returncode,
                'duracao_teste_s':seconds,'tempo_real_s':round(time.monotonic()-started,2),'codecs':codecs,'erro':error}
    except subprocess.TimeoutExpired:
        return {'url':url,'status':'inconclusivo','frames':0,'codecs':codecs,'erro':'Tempo limite no teste de reprodução'}

def category_for(video, catalog):
    event = video.get('event') or {}
    if isinstance(event.get('section'),dict) and event['section'].get('name'): return event['section']['name']
    for c in catalog['sidebar_categories']:
        if any(x['id']==event.get('id') for x in c.get('subItems',[])): return c['title']
    # Ao vivo é o agrupamento efetivo da página inicial. Não inventar gênero.
    return 'Ao vivo'

def evaluate(video, catalog, seconds):
    ch = video.get('channel') or {}
    result = {'id':str(ch.get('id',video['id'])),'name':ch.get('name',video.get('name','')).strip(),
              'logo':ch.get('image') or '', 'video_id':video['id'],'category':category_for(video,catalog),
              'page':SITE+'watch/'+video['id'],'attempts':[],'url':''}
    try: d = get_json('videos/'+video['id'])
    except Exception as e:
        result.update(status='inconclusivo',erro=str(e)); return result
    urls = urls_of(d)
    if not urls:
        result.update(status='inconclusivo',erro=('Bloqueio geográfico informado pela fonte; não contornar' if (d.get('geoBlockConfig') or {}).get('isGeoBlocked') else 'Sem HLS público liberado, ou conteúdo restrito'));return result
    for u in urls:
        a = probe(u,seconds);result['attempts'].append(a)
        if a['status']=='tocando': result.update(status='tocando',url=u); return result
    status = 'inativo' if all(a['status']=='inativo' for a in result['attempts']) else 'inconclusivo'
    result.update(status=status,url=urls[0]);return result

def merge_state(state, results, complete=True, freeze=False, run_id=None):
    state = copy.deepcopy(state)
    if not complete or freeze: return state, []
    run_id = run_id or now()
    if state.get('last_run_id') == run_id: return state, []
    entries = state.setdefault('channels',{}); removed = []
    for result in results:
        key = result['id']; old = entries.get(key)
        if result['status']=='tocando':
            entries[key] = {**(old or {}),**result,'failures':0,'last_ok':now()}
        elif result['status']=='inconclusivo':
            if old:
                # Nunca substituir um URL funcional por um candidato que não tocou.
                entries[key] = {**old,'status':'inconclusivo','attempts':result.get('attempts',[])}
            elif result.get('url'): entries[key] = {**result,'failures':0,'last_ok':None}
        elif old:
            failures = old.get('failures',0)+1
            if failures >= 6: del entries[key]; removed.append(key)
            else: entries[key] = {**old,'status':'inativo','failures':failures,'attempts':result.get('attempts',[])}
    state.update(last_run_id=run_id,updated_at=now(),version=1)
    return state, removed

def clean(value): return str(value or '').replace('"',"'").replace('\r',' ').replace('\n',' ').strip()

def playlist(entries, confirmed=False):
    lines = ['#EXTM3U','#EXTSIZE:medium']
    for c in sorted(entries.values(),key=lambda x:(x.get('category',''),x['name'].casefold(),x['id'])):
        if not c.get('url') or (confirmed and c.get('status')!='tocando'): continue
        lines += ['#EXTINF:-1 tvg-id="'+clean(c['id'])+'" tvg-name="'+clean(c['name'])+'" tvg-logo="'+clean(c.get('logo'))+'" group-title="'+clean(c.get('category','Ao vivo'))+'",'+clean(c['name']),
                  '#EXTGRP:'+clean(c.get('category','Ao vivo')),c['url']]
    return '\n'.join(lines)+'\n'

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--saida',default='data');ap.add_argument('--workers',type=int,default=4)
    ap.add_argument('--segundos',type=int,default=8);ap.add_argument('--catalogo-local',help='Reprocessar catálogo previamente salvo, sem nova coleta')
    args = ap.parse_args();out = Path(args.saida);out.mkdir(parents=True,exist_ok=True)
    if not 1<=args.workers<=12 or not 1<=args.segundos<=300:ap.error('workers 1..12, segundos 1..300')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise RuntimeError('Instale FFmpeg e FFprobe antes de continuar')
    state_path = out/'estado_canais.json'
    state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {'version':1,'channels':{}}
    try:
        catalog = json.loads(Path(args.catalogo_local).read_text(encoding='utf-8')) if args.catalogo_local else collect(args.workers)
        if not catalog.get('coleta_completa'):raise RuntimeError('Catálogo incompleto')
    except Exception as e:
        save(out/'ultima_execucao.json',{'data':now(),'coleta_completa':False,'preservado':True,'erro':str(e)})
        LOG.error('Falha de catálogo. Lista e contadores preservados: %s',e);return 1
    save(out/'catalogo.json',catalog)
    active = [v for v in catalog['videos'] if v.get('status')==12]
    with cf.ThreadPoolExecutor(args.workers) as ex:
        results = list(ex.map(lambda v:evaluate(v,catalog,args.segundos), active))
    # Uma transmissão pode mudar de ID; a identidade persistente é a do canal.
    rank={'tocando':3,'inconclusivo':2,'inativo':1};by_id={}
    for r in results:
        if r['id'] not in by_id or rank[r['status']]>rank[by_id[r['id']]['status']]:by_id[r['id']]=r
    channel_ids={x['id'] for x in catalog['channels']}
    for key,old in state.get('channels',{}).items():
        if key not in by_id:
            # Offline confirmado pelo catálogo completo, ou removido do catálogo.
            by_id[key]={**old,'status':'inativo','attempts':[],'erro':'Sem transmissão ativa na coleta completa'}
    results=list(by_id.values());tested=[r for r in results if r.get('attempts')]
    bad=sum(r['status']!='tocando' for r in tested)
    freeze=bool(state.get('channels')) and ((len(tested)>=5 and bad/len(tested)>=0.8) or (not active and len(state['channels'])>=5))
    run_id = os.getenv('GITHUB_RUN_ID') or now()
    new_state, removed=merge_state(state,results,True,freeze,run_id)
    from collections import Counter
    report={'data':now(),'coleta_completa':True,'protecao_apagao':freeze,'totais':dict(Counter(r['status'] for r in results)),
            'canais_catalogados':len(catalog['channels']),'conteudos_catalogados':len(catalog['videos']),
            'transmissoes_ativas_catalogadas':len(active),'removidos':removed,'testes':results,
            'observacao':'Decodificação por amostra; não comprova estabilidade prolongada nem reprodução na TV do usuário.'}
    save(out/'relatorio.json',report);save(out/'ultima_execucao.json',report)
    if not freeze:
        save(state_path,new_state)
        for name,confirmed in [('phiztv.m3u',False),('phiztv_confirmados.m3u',True)]:
            target=out/name;tmp=out/(name+'.tmp');tmp.write_text(playlist(new_state['channels'],confirmed),encoding='utf-8');tmp.replace(target)
    LOG.info('Resultado: %s; removidos: %s; proteção: %s',report['totais'],removed,freeze)
    return 0

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    sys.exit(main())
