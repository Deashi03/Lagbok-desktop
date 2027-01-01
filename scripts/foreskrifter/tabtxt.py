"""Linjerade tabeller -> stycken (en rad per plagg, 'Kolumnrubrik: text')."""
import sys,re
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import pdfplumber,tables,build
def cell(c):
    if not c:return ''
    c=c.replace('\u00ad\n','').replace('\u00ad','')
    out=[]
    for ln in c.split('\n'):
        ln=ln.strip()
        if not ln:continue
        if not out:out.append(ln);continue
        p=out[-1]
        if re.search(r'[a-zåäö]–$',p) and re.match(r'[a-zåäö]',ln):out[-1]=p[:-1]+ln;continue
        if re.match(r'\d{1,2}\.(\s|$)',ln) or (re.search(r'[.:]$',p) and re.match(r'[A-ZÅÄÖ]',ln) and not re.search(r'\b(max|ca|t\.ex|bl\.a|m\.m)\.$',p)):out.append(ln)
        else:out[-1]=build.join(p,ln)
    t=' ¦ '.join(out)
    t=re.sub(r'ORD-?\s?NINGS-?\s?VAKT','ORDNINGSVAKT',t)
    t=re.sub(r'([a-zåäö])– ([a-zåäö])',r'\1\2',t)
    t=re.sub(r'([b-df-hj-np-tv-xz])\1\1',r'\1\1',t)
    return re.sub(r'[ \t]+',' ',t).strip()
def get(path,pages):
    res=[]
    with pdfplumber.open(path) as pdf:
        for i in pages:
            p=pdf.pages[i-1]
            for t in tables.prep(p).find_tables():
                res.append((i,t.bbox[1],[[cell(c) for c in row] for row in t.extract()]))
    return res
