import re,html,json,sys,glob
out=[]
for f in sorted(glob.glob('/tmp/src/pol/p[0-9].html')):
    t=open(f,encoding='utf-8').read()
    for blk in re.split(r'<div class="c-regulation">',t)[1:]:
        blk=blk.split('</li>')[0]
        title=html.unescape(re.search(r'c-regulation__title">\s*<span>(.*?)</span>',blk,re.S).group(1)).strip()
        labels=[re.sub(r'\s+',' ',html.unescape(x)).strip() for x in re.findall(r'c-regulation__label[^>]*>(.*?)</div>',blk,re.S)]
        docs=[]
        parts=re.split(r'<h4[^>]*>(.*?)</h4>',blk,flags=re.S)
        for i in range(1,len(parts),2):
            kind=html.unescape(parts[i]).strip()
            for m in re.finditer(r'<a href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a href|$)',parts[i+1],re.S):
                d=re.search(r'datetime="([^"]+)"',m.group(3))
                docs.append({'kind':kind,'url':m.group(1),'label':re.sub(r'\s+',' ',html.unescape(m.group(2))).strip(),'from':d.group(1) if d else None,'note':re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',m.group(3))).strip()})
        out.append({'title':title,'labels':labels,'docs':docs,'page':f[-7:]})
json.dump(out,open('/tmp/work/pol_list.json','w'),ensure_ascii=False,indent=1)
print(len(out))
for o in out:
    print(o['labels'],'|',o['title'][:90])
    for d in o['docs']:print('    ',d['kind'],'|',d['label'],'|',d['from'],'|',d['url'].split('/')[-2 if d['url'].endswith('/') else -1])
