"""Bygger register.json: metadata för varje föreskrift (id, FAP-nummer, källa, ändringar)."""
import json,re,sys,os
W=os.path.dirname(os.path.abspath(__file__))
P=json.load(open(W+'/pol_list.json'));A=json.load(open(W+'/akl_list.json'));J=json.load(open(W+'/jobs.json'))
reg={}
def pid(label):
    m=re.match(r'(PMFS|RPSFS)\s(\d{4})[:-]0*(\d+)',label);return '%s %s:%s'%(m.group(1),m.group(2),m.group(3))
for e in P:
    key=re.sub(r'[^A-Za-z0-9]+','-',e['labels'][0]);docs=e['docs']
    s=[d for d in docs if d['kind'].startswith('S')];g=[d for d in docs if d['kind'].startswith('G')];a=[d for d in docs if d['kind'].startswith('Ä')]
    src=(s or g)[0]
    fap=next((l for l in e['labels'] if l.startswith('FAP')),'')
    m=re.match(r'FAP\s*(\d+)\s*-\s*0*(\d+)',fap)
    reg[key]={'id':pid(e['labels'][0]),'authority':'Polismyndigheten','fap':'FAP %s-%s'%(m.group(1),m.group(2)) if m else '',
      'title':e['title'],'pdf':'https://polisen.se'+src['url'],'kind':src['kind'],'from':g[0].get('from',''),
      'amendments':[{'id':pid(d['label']),'from':d.get('from',''),'pdf':'https://polisen.se'+d['url']} for d in a],
      'page':'https://polisen.se/lagar-och-regler/polismyndighetens-forfattningssamling/'}
R=open(W+'/regelf.txt',encoding='utf-8').read()
# registret: Grundförfattning ÅFS x … följt av Ändringsförfatt- ÅFS y
am={};cur=None
for line in R.split('\n'):
    m=re.match(r'Grundförfattning\s+ÅFS (\d{4}:\d+)',line)
    if m:cur=m.group(1);am[cur]=[];continue
    m=re.match(r'Ändringsförfatt-\s+ÅFS (\d{4}:\d+)',line)
    if m and cur and m.group(1)!=cur:am[cur].append(m.group(1))
byfile={a['file']:a for a in A}
for key,f in J.items():
    if not key.startswith('AFS'):continue
    n=key[4:].replace('-',':',1);a=byfile[f]
    reg[key]={'id':'ÅFS '+n,'authority':'Åklagarmyndigheten','fap':'','title':'','pdf':'https://www.aklagare.se'+a['url'],
      'kind':'Konsoliderad version' if a['cons'] else 'Grundföreskrift','from':'','amendments':[{'id':'ÅFS '+x} for x in am.get(n,[])],
      'page':'https://www.aklagare.se/om-oss/dokument/gallande-forfattningar-i-dess-nuvarande-lydelse/'}
json.dump(reg,open(W+'/register.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
if __name__=='__main__':
    for k,r in reg.items():
        if k.startswith('AFS'):
            t=open('/tmp/work/out/%s.txt'%k,encoding='utf-8').read()
            note=re.search(r'@note Konsoliderad.*?(ÅFS \d{4}:\d+)',t);last=r['amendments'][-1]['id'] if r['amendments'] else '-'
            print(k,r['kind'][:5],'| text:',note.group(1) if note else '-','| register:',last,'' if (note.group(1) if note else '-')==last else '  <<<<<')
