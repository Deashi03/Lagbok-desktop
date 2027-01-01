import sys,json,os,re,traceback,io
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import build,markup
os.makedirs('/tmp/work/out',exist_ok=True)
L=json.load(open('/tmp/work/pol_list.json'))
jobs=[]
COMPOSE={}
def pid(label):
    m=re.match(r'(PMFS|RPSFS)\s(\d{4})[:-]0*(\d+)',label);return '%s %s:%s'%(m.group(1),m.group(2),m.group(3))
for e in L:
    docs=e['docs'];s=[d for d in docs if d['kind'].startswith('S')];g=[d for d in docs if d['kind'].startswith('G')];a=[d for d in docs if d['kind'].startswith('Ä')]
    src=(s or g)[0]
    key=re.sub(r'[^A-Za-z0-9]+','-',e['labels'][0])
    jobs.append((key,src['file']))
    if s or a:COMPOSE[key]={'g':g[0]['file'],'gid':pid(e['labels'][0]),'a':[(pid(d['label']),d['file']) for d in a],'s':bool(s)}
A=json.load(open('/tmp/work/akl_list.json'))
AK={}
for a in A:
    m=re.match(r'ÅFS (\d{4}):0*(\d+)',a['text'])
    if not m:continue
    k='AFS-%s-%s'%(m.group(1),m.group(2))
    if a['cons']:AK[k]=a['file']
    else:AK.setdefault(k+'_o',a['file'])
GALL=['2005:9','2005:17','2005:19','2005:25','2005:30','2005:31','2007:3','2007:5','2010:6','2011:2','2011:6','2011:9','2012:2','2013:3','2014:15','2014:16','2015:2','2019:3','2022:8','2023:2','2023:5','2023:7','2025:1','2026:6']
for g in GALL:
    k='AFS-'+g.replace(':','-')
    f=AK.get(k) or AK.get(k+'_o')
    jobs.append((k,f))
json.dump(dict(jobs),open('/tmp/work/jobs.json','w'),indent=1)
if len(sys.argv)>1:jobs=[j for j in jobs if re.search(sys.argv[1],j[0])]
for key,f in jobs:
    try:
        build.HYPH_LOG.clear();build.SH_LOG.clear()
        d=build.build(f);o=build.finish(d)
        if key in COMPOSE and COMPOSE[key]['s']:
            c=COMPOSE[key]
            g=build.finish(build.build(c['g']))
            o['title']=g['title'];o['decided']=g['decided'];o['preamble']=g['preamble'];o['notes']=g['notes']+o['notes']
            tr=[dict(t,sfs=t['sfs'] or c['gid']) for t in g['transitions']]
            for aid,af in c['a']:
                ad=build.finish(build.build(af,{'any_first':True}))
                tr+=[dict(t,sfs=aid) for t in ad['transitions']]
                if not ad['transitions']:
                    txt=ad['preamble'] or ' '.join(i['text'] for c2 in ad['chapters'] for i in c2['items'] if i['type']=='para')
                    tr.append({'sfs':aid,'text':txt});print('   (ingress som ikraftträdande)',aid,'|',txt[:150])
            o['transitions']=tr
            o['signature']=g['signature']
        fh=open('/tmp/work/out/%s.txt'%key,'w',encoding='utf-8');markup.write(o,fh);fh.close()
        json.dump(o,open('/tmp/work/out/%s.json'%key,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
        open('/tmp/work/out/%s.hyph'%key,'w').write('\n'.join('%s-%s'%(a,b) for a,b,c in build.HYPH_LOG)+'\n--SH--\n'+'\n'.join(build.SH_LOG))
        np=sum(1 for c in o['chapters'] for i in c['items'] if i['type']=='para');nh=sum(1 for c in o['chapters'] for i in c['items'] if i['type']=='heading')
        un=sum(1 for c in o['chapters'] for i in c['items'] if i['type']=='para' and i.get('unnumbered'))
        print('%-14s kap%-2d §%-3d onr%-2d rub%-3d ikr%d bil%d fn%d hy%d | %s'%(key,len(o['chapters']),np,un,nh,len(o['transitions']),len(o['appendix']),len(o['footnotes']),len(build.HYPH_LOG),o['title'][:60]))
    except Exception as ex:
        print(key,'ERR',repr(ex)[:200]);traceback.print_exc(limit=2)
