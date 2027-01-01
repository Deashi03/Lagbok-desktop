"""Tabeller ur PDF (pdfplumber, linjerade tabeller). Mjuka bindestreck inne i en rad tas bort; i radslut fogas ordet ihop."""
import sys,pdfplumber,json,re
def clean(c):
    if c is None:return ''
    c=re.sub(r'\u00ad\s*\n\s*','',c).replace('\u00ad','')
    c=re.sub(r'(\w)-\n(?=[a-zåäö])',r'\1-§§',c)
    c=re.sub(r'\s*\n\s*',' ',c).replace('-§§','-').strip()
    return c
def prep(p):
    chars=p.chars;drop=set()
    for c in chars:
        if c['text']=='\u00ad':
            mid=any(abs(d['top']-c['top'])<3 and d is not c and d['text'].strip() and -1.5<d['x0']-c['x0']<6 for d in chars)
            if mid:drop.add(id(c))
    ids={(round(c['x0'],2),round(c['top'],2)) for c in chars if id(c) in drop}
    return p.filter(lambda o:not(o.get('object_type')=='char' and o.get('text')=='\u00ad' and (round(o['x0'],2),round(o['top'],2)) in ids))
def tables(path,pages=None,settings=None):
    out=[]
    with pdfplumber.open(path) as pdf:
        for i,p in enumerate(pdf.pages,1):
            if pages and i not in pages:continue
            for t in prep(p).extract_tables(settings or {}):
                out.append((i,[[clean(c) for c in row] for row in t]))
    return out
if __name__=='__main__':
    pg=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else None
    for i,t in tables(sys.argv[1],pg):
        print('=== sida',i,'rader',len(t))
        for r in t:print(' | '.join(r))
