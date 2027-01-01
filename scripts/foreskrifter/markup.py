"""Läsbart mellanformat för granskning och handrättning.
@nyckel värde            metadata (title, decided, note)
@preamble … (stycken)    ingress
= 1 kap. Rubrik          kapitel
# Rubrik                 rubrik
§ 3 a {PMFS 2023:13}     paragraf (§ - = onumrerad)
text                     stycken skiljs av tom rad; radbrytning i stycke skrivs ' ¦ '
@transitions [id]        ikraftträdande- och övergångsbestämmelser
@appendix Titel          bilaga
"""
import re,json
def write(o,fh):
    w=lambda s='':fh.write(s+'\n')
    w('@title '+o['title']);w('@decided '+o['decided'])
    for nt in o.get('notes',[]):w('@note '+nt)
    w('@preamble');w(o['preamble'].replace('\n\n','\n\n'));w()
    for ch in o['chapters']:
        if ch['number']!='0':w('= %s kap. %s'%(ch['number'],ch['title']));w()
        for it in ch['items']:
            if it['type']=='heading':w('# '+it['text']+('   <<%s>>'%it['_lv'] if it.get('_lv') else ''));w();continue
            w('§ %s%s'%(it['number'] or '-',' {'+it['amendedBy']+'}' if it.get('amendedBy') else ''))
            for p in it['text'].split('\n\n'):w(p.replace('\n',' ¦ '));w()
    for t in o['transitions']:
        if isinstance(t,dict):w('@transitions '+t.get('sfs',''));t=t['text']
        else:w('@transitions')
        for p in t.split('\n\n'):w(p.replace('\n',' ¦ '));w()
    for a in o['appendix']:
        w('@appendix '+a['title'])
        for p in a['text'].split('\n\n'):w(p.replace('\n',' ¦ '));w()
    if o.get('signature'):w('@signature '+' / '.join(o['signature']))
def read(text):
    o={'title':'','decided':'','notes':[],'preamble':'','chapters':[{'number':'0','title':'','items':[]}],'transitions':[],'appendix':[],'signature':[]}
    cur=None;buf=[]
    def flush():
        nonlocal buf
        paras=[p for p in re.split(r'\n\s*\n','\n'.join(buf).strip()) if p.strip()]
        paras=[re.sub(r'\s*\n\s*',' ',p).replace(' ¦ ','\n').strip() for p in paras]
        text='\n\n'.join(paras);buf=[]
        if cur is None:return
        if cur[0]=='preamble':o['preamble']=text
        elif cur[0]=='para':cur[1]['text']=text
        elif cur[0]=='trans':cur[1]['text']=text
        elif cur[0]=='app':cur[1]['text']=text
    for line in text.split('\n'):
        m=re.match(r'^@(\w+)\s?(.*)$',line)
        if m:
            flush();k,v=m.group(1),m.group(2).strip()
            if k=='title':o['title']=v;cur=None
            elif k=='decided':o['decided']=v;cur=None
            elif k=='note':o['notes'].append(v);cur=None
            elif k=='preamble':cur=('preamble',None)
            elif k=='transitions':t={'sfs':v,'text':''};o['transitions'].append(t);cur=('trans',t)
            elif k=='appendix':a={'title':v,'text':''};o['appendix'].append(a);cur=('app',a)
            elif k=='signature':o['signature']=v.split(' / ');cur=None
            else:raise ValueError('okänd nyckel '+k)
            continue
        m=re.match(r'^= (\d+(?: [a-z])?) kap\.\s*(.*)$',line)
        if m and (cur is None or cur[0] in('para','preamble','head')):
            flush();ch={'number':m.group(1),'title':m.group(2).strip(),'items':[]}
            if o['chapters'][-1]['number']=='0' and not o['chapters'][-1]['items']:o['chapters'][-1]=ch
            else:o['chapters'].append(ch)
            cur=('head',None);continue
        m=re.match(r'^# (.*?)(?:\s+<<.*>>)?$',line)
        if m and (cur is None or cur[0] in('para','preamble','head')):
            flush();o['chapters'][-1]['items'].append({'type':'heading','text':m.group(1).strip(),'editorial':False});cur=('head',None);continue
        m=re.match(r'^§ (-|\d+(?: [a-z])?)(?: \{(.*?)\})?\s*$',line)
        if m and (cur is None or cur[0] in('para','preamble','head')):
            flush();it={'type':'para','number':'' if m.group(1)=='-' else m.group(1),'text':''}
            if m.group(1)=='-':it['unnumbered']=True
            if m.group(2):it['amendedBy']=m.group(2)
            o['chapters'][-1]['items'].append(it);cur=('para',it);continue
        buf.append(line)
    flush()
    return o
