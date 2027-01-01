"""Granskar de omvandlade texterna i texter/: paragrafföljd, kapitel, onumrerade stycken och misstänkta styckebrytningar.
  python scripts/foreskrifter/lint.py [regex] [-v]"""
import re,sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import markup
def num(n):
    m=re.match(r'(\d+)(?: ([a-z]))?$',n);return (int(m.group(1)),m.group(2) or '') if m else None
def lint(key,o):
    out=[]
    chn=[int(c['number']) for c in o['chapters'] if c['number'].isdigit() and c['number']!='0']
    for a,b in zip(chn,chn[1:]):
        if b!=a+1:out.append('kapitelhopp %d→%d'%(a,b))
    if not o['transitions']:out.append('saknar ikraftträdande')
    if not o['preamble']:out.append('saknar ingress')
    anynum=any(i['type']=='para' and not i.get('unnumbered') for c in o['chapters'] for i in c['items'])
    for c in o['chapters']:
        prev=None;paras=[i for i in c['items'] if i['type']=='para']
        if not paras:out.append('kap %s utan paragrafer'%c['number'])
        for i,it in enumerate(c['items']):
            if it['type']=='heading':
                if len(it['text'])>110 or re.search(r'[.,;:]$',re.sub(r'm\.\s?m\.$|m\.fl\.$|etc\.$','',it['text'])):out.append('rubrik? %s: %s'%(c['number'],it['text'][:70]))
                continue
            w='%s:%s'%(c['number'],it['number'] or '-')
            if it.get('unnumbered') and anynum and not re.match(r'Allmän(?:na|t) råd',it['text']):out.append('onumrerad %s: %s'%(w,it['text'][:70].replace('\n',' ¦ ')))
            else:
                n=num(it['number'])
                if prev and n and not (n==(prev[0]+1,'') or (n[0]==prev[0] and n[1]>prev[1])):out.append('paragrafhopp %s: %s→%s'%(c['number'],prev,n))
                if prev is None and n and n!=(1,''):out.append('börjar på %s'%w)
                prev=n or prev
            ps=it['text'].split('\n\n')
            if not it['text'].strip():out.append('tom %s'%w)
            for j,p in enumerate(ps):
                if re.search(r'\w- \w',p) and not re.search(r'\w- (?:och|eller|samt|respektive|resp\.|och/eller|,)',p):out.append('avstavning? %s: %s'%(w,re.search(r'.{0,25}\w- \w.{0,20}',p).group(0)))
                if '\u00ad' in p or '  ' in p:out.append('tecken %s'%w)
                if j and re.match(r'[a-zåäö]',p) and not re.match(r'[a-zåäö]\)|[ivx]+\)',p):
                    q=ps[j-1]
                    if not re.search(r'[:,;]$|\b(?:och|eller|samt)$',q) and '\n' not in p and not re.match(r'– ',q):out.append('gement stycke %s: …%s ¶ %s'%(w,q[-40:],p[:40]))
                if j<len(ps)-1 and not re.search(r'[.:;,?!)”"…]$|\b(?:och|eller|samt|[¹²³⁴⁵⁶⁷⁸⁹⁰]+)$',p) and '\n' not in p and len(p)>60 and not re.match(r'(Allmän|\d+[.)]|[a-z]\)|–)',p) and not re.match(r'(\d+[.)]|[a-z]\)|–|-|•) ',ps[j+1]):
                    out.append('öppet slut %s: …%s ¶ %s'%(w,p[-45:],ps[j+1][:30]))
                if len(p)>2500:out.append('långt stycke %s (%d)'%(w,len(p)))
            if ps and not re.search(r'[.:;,?!)”"…]$|[¹²³⁴⁵⁶⁷⁸⁹⁰]$',ps[-1].replace('\n',' ').rstrip()) and len(ps[-1])>3 and ' ¦ ' not in ps[-1] and '\n' not in ps[-1]:out.append('slutar öppet %s: …%s'%(w,ps[-1][-60:]))
            if re.search(r'(?m)^\d+ (?:[a-z] )?§ [A-ZÅÄÖ]',it['text']):out.append('inbäddad paragraf %s'%w)
            if re.search(r'(?m)^Allmän(?:na|t) råd\s*$',it['text']) and re.search(r'(?m)^Allmän(?:na|t) råd\s*$\s*\Z',it['text']):out.append('tomt allmänt råd %s'%w)
    return out
if __name__=='__main__':
    rx=next((a for a in sys.argv[1:] if not a.startswith('-')),'');v='-v' in sys.argv;clean=[]
    for f in sorted((HERE/'texter').glob('*.txt')):
        if rx and not re.search(rx,f.stem):continue
        msgs=lint(f.stem,markup.read(f.read_text(encoding='utf-8')))
        if not msgs:clean.append(f.stem);continue
        print('%s: %d'%(f.stem,len(msgs)))
        if v:
            for m in msgs:print('   ',m)
    print(len(clean),'utan anmärkning')
