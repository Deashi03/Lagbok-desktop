import json,re,subprocess,os,html,sys
os.makedirs('/tmp/src/pol/pdf',exist_ok=True);os.makedirs('/tmp/src/akl/pdf',exist_ok=True)
jobs=[]
L=json.load(open('/tmp/work/pol_list.json'))
# lägg till sammanställda versioner
import glob
for f in sorted(glob.glob('/tmp/src/pol/p[0-9].html')):
    t=open(f,encoding='utf-8').read()
    for blk in re.split(r'<div class="c-regulation">',t)[1:]:
        blk=blk.split('</li>\n            <li class="c-list__item--block')[0]
        lab=re.sub(r'\s+',' ',html.unescape(re.search(r'c-regulation__label[^>]*>(.*?)</div>',blk,re.S).group(1))).strip()
        m=re.search(r'Sammanställd version</h4>(.*)',blk,re.S)
        e=[x for x in L if x['labels'][0]==lab][0]
        e['docs']=[d for d in e['docs'] if d['kind']!='Sammanställd version']
        if m:
            for u in re.findall(r'<a href="([^"]+)"',m.group(1)):
                e['docs'].append({'kind':'Sammanställd version','url':u,'label':lab,'from':None})
for e in L:
    for i,d in enumerate(e['docs']):
        key=re.sub(r'[^A-Za-z0-9]+','-',e['labels'][0])+'__'+{'Grundföreskrift':'g','Ändringsföreskrift':'a','Sammanställd version':'s'}[d['kind']]+str(i)
        d['file']='/tmp/src/pol/pdf/'+key+'.pdf'
        jobs.append(('https://polisen.se'+d['url'],d['file']))
json.dump(L,open('/tmp/work/pol_list.json','w'),ensure_ascii=False,indent=1)
A=[]
for src in('gallande','fs'):
    t=open('/tmp/src/akl/%s.html'%src,encoding='utf-8').read()
    for m in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',t,re.S):
        u=m.group(1)
        if '/globalassets/dokument/afs-' not in u:continue
        txt=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',m.group(2)))).strip()
        name=u.rstrip('/').split('/')[-1]
        if not name.endswith('.pdf'):name+='.pdf'
        cons='enbart-konsoliderade' in u
        fn='/tmp/src/akl/pdf/'+('k_' if cons else 'o_')+name
        if any(a['file']==fn for a in A):continue
        A.append({'url':u,'text':txt,'cons':cons,'file':fn,'listed':src})
        jobs.append(('https://www.aklagare.se'+u,fn))
json.dump(A,open('/tmp/work/akl_list.json','w'),ensure_ascii=False,indent=1)
print(len(jobs))
bad=0
for u,f in jobs:
    if os.path.exists(f) and os.path.getsize(f)>1000:continue
    r=subprocess.run(['curl','-sS','-L','--retry','3','-o',f,'-w','%{http_code}',u],capture_output=True,text=True)
    if r.stdout.strip()!='200' or open(f,'rb').read(4)!=b'%PDF':
        bad+=1;print('BAD',r.stdout,u)
print('bad',bad)
