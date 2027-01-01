"""Textnivå: 'Etikett | text' + fortsättningsstycke -> 'Etikett: text ...' inom bilagor."""
import sys,re
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));import build
p=sys.argv[1];s=open(p,encoding='utf-8').read()
i=s.index('@appendix');head,app=s[:i],s[i:]
P=app.split('\n\n');out=[]
LAB=r'(Ämne|Innehåll|Mål|Genomförande|Beräknad tid|Examination|Totalt)'
for x in P:
    m=re.match(LAB+r' \| (.+)$',x,re.S) or re.match(r'(Genomförande|Beräknad tid) (?!\|)(.+)$',x,re.S)
    if m:out.append(m[1]+': '+m[2]);continue
    if out and re.match(LAB+': ',out[-1]) and not x.startswith('@') and not re.match(r'[-–−] |\d+\. ',x) and (re.match(r'[a-zåäö(0-9]',x) or not re.search(r'[.:]$',out[-1])) and not re.match(LAB+r'\b',x):
        out[-1]=build.join(out[-1],x);continue
    out.append(x)
open(p,'w',encoding='utf-8').write(head+'\n\n'.join(out))
