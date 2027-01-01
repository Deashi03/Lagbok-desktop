#!/usr/bin/env python3
"""Lägger in Polismyndighetens (PMFS/RPSFS, FAP) och Åklagarmyndighetens (ÅFS) föreskrifter i lagboken.

Källan är de granskade texterna i scripts/foreskrifter/texter/*.txt (formatet beskrivs i markup.py) och
uppgifterna i register.json. Skriver data/laws/<id>.json och posterna i data/catalog.json.

  python scripts/foreskrifter/to_lagbok.py
Kör därefter node scripts/build_indexes.js."""
import json,re,sys,datetime as dt
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import markup
REG=json.loads((HERE/'register.json').read_text(encoding='utf-8'))
EXTRA=json.loads((HERE/'extra.json').read_text(encoding='utf-8')) if (HERE/'extra.json').exists() else {}
SECTIONS=[{'id':'pmfs','name':'Polismyndighetens föreskrifter och allmänna råd (FAP)'},{'id':'afs','name':'Åklagarmyndighetens föreskrifter och allmänna råd (ÅFS)'}]
MONTHS='januari februari mars april maj juni juli augusti september oktober november december'.split()
def slug(i):return re.sub(r'[: ]','-',i.replace('Å','A'))
def idkey(i):
    m=re.search(r'(\d{4}):(\d+)',i);return (int(m.group(1)),int(m.group(2)))
def date_in(text):
    m=re.search(r'träder\s+i\s*kraft\s+den\s+(\d{1,2})\s+(%s)\s+(\d{4})'%'|'.join(MONTHS),text)
    return '%s-%02d-%02d'%(m.group(3),MONTHS.index(m.group(2))+1,int(m.group(1))) if m else ''
def convert(key,fetched):
    r=dict(REG[key]);r.update(EXTRA.get(key,{}))
    o=markup.read((HERE/'texter'/(key+'.txt')).read_text(encoding='utf-8'))
    title=re.sub(r'\s+',' ',o['title'] or r.get('title')).strip().rstrip(';¹ ')
    # Ämnet ("OC-spray (pepparspray)") visas i listor, där alla titlar annars börjar likadant.
    short=re.sub(r'^.*?\b(?:föreskrifter och allmänna råd|allmänna råd|föreskrifter|anvisningar)\s+(?:om|för|till|angående|med)\s+','',title)
    short=short[0].upper()+short[1:]
    chapters=[];gone=[]
    for ch in o['chapters']:
        items=[];n=0
        for it in ch['items']:
            if it['type']=='heading':items.append({'type':'heading','text':it['text'],'editorial':False});continue
            p={'type':'para','number':it['number'],'text':it['text']}
            if it.get('unnumbered'):n+=1;p['number']='r%d'%n;p['unnumbered']=True
            if it.get('amendedBy'):p['amendedBy']=it['amendedBy']
            if re.match(r'(?i)^(?:(?:har\s+)?upphävts\s+genom|upphävd)\b',it['text']) and len(it['text'])<120:p['repealed']=True
            items.append(p)
        # rubriker pekar på nästa paragraf; rubriker utan paragraf efter sig tas bort
        waiting=[]
        for x in items:
            if x['type']=='heading':waiting.append(x)
            else:
                for h in waiting:h['nextPara']=x['number']
                waiting=[]
        items=[x for x in items if x['type']!='heading' or x.get('nextPara')]
        if waiting:print('  rubrik utan text:',key,[h['text'] for h in waiting])
        c={'number':ch['number'],'title':ch['title'],'items':items}
        if not any(x['type']=='para' for x in items):print('  kapitel utan paragrafer:',key,ch['number']);continue
        paras=[x for x in items if x['type']=='para']
        if ch['number']!='0' and len(paras)==1 and paras[0].get('repealed') and paras[0].get('unnumbered'):
            gone.append({'number':ch['number'],'title':ch['title']});continue
        chapters.append(c)
    if not chapters:return None
    trans=[{'sfs':t['sfs'],'text':t['text']} for t in o['transitions'] if t['text'].strip()]
    ids=[t['sfs'] for t in trans if t['sfs'] and t['sfs']!=r['id']]+[a['id'] for a in r.get('amendments',[]) if r['kind']!='Grundföreskrift' or r.get('consolidated')]
    for nt in o['notes']:ids+=re.findall(r'(?:PMFS|RPSFS|ÅFS) \d{4}:\d+',nt) if re.search(r'(?i)ändr',nt) else []
    ids=sorted(set(i for i in ids if i!=r['id']),key=idkey)
    pre=[o['preamble']]+[n for n in o['notes'] if not re.match(r'(?i)(Grundförfattning|Ändringsförfattning|Konsoliderad)',n)]
    d={'sfs':r['id'],'title':title,'officialTitle':title+' ('+r['id']+')','sourceUrl':r['pdf'],'sourcePage':r['page'],'authority':r['authority'],
       'parser':'PDF','fetchedAt':fetched,'latestAmendment':ids[-1] if ids else None}
    if r.get('fap'):d['fap']=r['fap']
    if o['decided']:d['decided']=o['decided']
    if ids:d['amendedTo']=ids[-1]
    if any(pre):d['preamble']='\n\n'.join(p for p in pre if p)
    start=r.get('inForce') or date_in(' '.join(t['text'] for t in trans if t['sfs'] in('',r['id']))) or r.get('from','')
    if start and start>dt.date.today().isoformat():d['inForce']={'date':start}
    if r.get('repealAt'):d['repealAt']=r['repealAt']
    d['chapters']=chapters;d['transitions']=trans
    if gone:d['repealedChapters']=gone
    if o['appendix']:d['appendix']='\n\n'.join((a['title']+'\n\n'+a['text']).strip() for a in o['appendix'])
    (ROOT/'data/laws'/(slug(r['id'])+'.json')).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    fap=r.get('fap','');al=[r['id']]
    m=re.match(r'(\w+) (\d{4}):(\d+)$',r['id'])
    if len(m.group(3))==1:al.append('%s %s:0%s'%m.groups())
    if fap:
        a,b=re.match(r'FAP (\d+)-(\d+)',fap).groups();al+=[fap]+(['FAP %s-0%s'%(a,b)] if len(b)==1 else [])
    e={'sfs':r['id'],'name':title,'type':'föreskrift','aliases':[],'chaptered':chapters[0]['number']!='0','check':title.lower(),
       'section':'pmfs' if r['id'][0] in 'PR' else 'afs','searchAliases':al+r.get('tags',[])}
    if fap:e['fap']=fap
    if short!=title:e['short']=short
    e['url']=r['pdf']
    return e
def run():
    cat_file=ROOT/'data/catalog.json';cat=json.loads(cat_file.read_text(encoding='utf-8'))
    old={l['sfs']:l for l in cat['laws'] if l['type']=='föreskrift'}
    fetched=dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    entries=[]
    for key in REG:
        if not (HERE/'texter'/(key+'.txt')).exists():print('saknar text:',key);continue
        e=convert(key,fetched)
        if e:entries.append(e)
        else:print('ingen text:',key)
    # Utgångna föreskrifter tas bort ur data/laws.
    for sfs in set(old)-{e['sfs'] for e in entries}:(ROOT/'data/laws'/(slug(sfs)+'.json')).unlink(missing_ok=True)
    def order(e):
        m=re.match(r'FAP (\d+)-(\d+)',e.get('fap',''));sec=e['section']!='pmfs';return (sec,0,int(m.group(1)),int(m.group(2))) if m else (sec,1)+idkey(e['sfs'])
    entries.sort(key=order)
    ids=[s['id'] for s in cat['sections']]
    for s in SECTIONS:
        if s['id'] not in ids:
            ids=[x['id'] for x in cat['sections']];cat['sections'].insert(max(ids.index('polis'),ids.index('pmfs') if 'pmfs' in ids else 0)+1,s)
    # Posterna står i avdelningarnas ordning, som resten av katalogen.
    rest=[l for l in cat['laws'] if l['type']!='föreskrift']
    at=max(i for i,l in enumerate(rest) if l['section']=='polis')+1
    cat['laws']=rest[:at]+entries+rest[at:]
    cat.pop('fap',None);cat.pop('fapCheckedAt',None)
    cat['foreskrifterCheckedAt']=fetched[:10]
    cat_file.write_text(json.dumps(cat,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(entries),'föreskrifter inlagda')
if __name__=='__main__':run()
