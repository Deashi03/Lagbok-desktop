"""Rader -> strukturerad föreskrift (kapitel, rubriker, paragrafer, allmänna råd, bilagor)."""
import re,collections,sys,json
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pdfparse import extract
PARA=re.compile(r'^(\d{1,3})\s?([a-z])?\s?§(?!§)\s*')
KAP=re.compile(r'^(\d{1,2})\s?([a-z])?\s?kap\.\s*(.*)$')
LIST=re.compile(r'^(?:\d{1,2}\.|\d{1,2}\)|[a-zåäö]\)|[a-zåäö]\.|[–−‒•\-]|\uf0b7|·)\s+\S')
PAGENO=re.compile(r'^(?:\d{1,3}|\d{1,3}\s?\(\d{1,3}\)|[–-]\s?\d{1,3}\s?[–-])$')
def column(lines,S):
    """Textspaltens vänster- och högerkant på en sida."""
    body=[l for l in lines if abs(l.size-S)<=0.6 and l.style in('R','M') and l.x1-l.x0>120]
    if not body:
        body=[l for l in lines if l.x1-l.x0>120]
    if not body:return None
    c=collections.Counter()
    for l in body:c[round(l.x0)]+=len(l.text)
    L=c.most_common(1)[0][0]
    # vänsterkanten är den minsta vanliga x0 (indrag ligger till höger om den)
    cands=[x for x,n in c.items() if n>=0.12*sum(c.values()) or n>=0.5*c[L]]
    L=min(cands)
    xs=sorted(l.x1 for l in body if l.x0<L+60)
    R=xs[int(len(xs)*0.97)] if xs else L+300
    return L,R
def clean_pages(doc,keep_margin=False):
    S=doc['S'];out=[];margin=[];cols=[]
    # tryckeriets märkning ("… .fm Page 2 Thursday, June 7, 2012") hör inte till texten
    for p in doc['pages']:p['lines']=[l for l in p['lines'] if not re.search(r'\.fm\s+Page\s*\S+\s+\w+day,',l.text)]
    for p in doc['pages']:
        col=column(p['lines'],S);cols.append(col)
    # sidor utan egen spalt (bilder, tabeller) ärver närmaste spalt med samma paritet
    for i,c in enumerate(cols):
        if c is None:
            for j in list(range(i-2,-1,-2))+list(range(i+2,len(cols),2))+list(range(len(cols))):
                if 0<=j<len(cols) and cols[j]:cols[i]=cols[j];break
    # spalten ligger lika på alla sidor med samma paritet; en sida med mest indragen text får inte flytta kanten
    for par in (0,1):
        c=collections.Counter()
        for i,col in enumerate(cols):
            if col and i%2==par:c[round(col[0])]+=sum(len(l.text) for l in doc['pages'][i]['lines'])
        if not c:continue
        tot=sum(c.values())
        common=[x for x,n in c.items() if n>=0.2*tot]
        for i,col in enumerate(cols):
            if col and i%2==par:
                near=[x for x in common if 3<col[0]-x<=45]
                if near and c[round(col[0])]<0.2*tot:
                    x=max(near);R=[cc[1] for j,cc in enumerate(cols) if cc and j%2==par and abs(round(cc[0])-x)<=1]
                    cols[i]=(x,max(R) if R else col[1])
    # samma spaltbredd på alla sidor
    wc=collections.Counter()
    for i,col in enumerate(cols):
        if col:wc[round(col[1]-col[0])]+=sum(len(l.text) for l in doc['pages'][i]['lines'])
    if wc:
        W=wc.most_common(1)[0][0]
        cols=[(c[0],c[0]+W) if c and abs((c[1]-c[0])-W)>2 and wc[round(c[1]-c[0])]<0.25*sum(wc.values()) else c for c in cols]
    from pdfparse import Line,seg_text,seg_style
    for p,col in zip(doc['pages'],cols):
        L,R=col if col else (0,p['w'])
        # rad som sträcker sig ut i marginalen delas vid spaltkanten
        fixed=[]
        for l in p['lines']:
            if col and l.x0<R-20 and l.x1>R+8:
                a=[w for w in l.words if w['x0']<=R+2];b=[w for w in l.words if w['x0']>R+2]
                if a and b and b[0]['x0']-a[-1]['x1']>4:
                    for ws in (a,b):
                        n=Line();n.page=l.page;n.top=l.top;n.bottom=l.bottom;n.x0=ws[0]['x0'];n.x1=ws[-1]['x1'];n.text=seg_text(ws);n.style,n.size=seg_style(ws);n.words=ws;n.gap=0;n.sup=False
                        fixed.append(n)
                    continue
            fixed.append(l)
        p['lines']=fixed
        kept=[]
        for l in p['lines']:
            if l.x0>R+3 or l.x1<L-3:
                margin.append(l);continue
            kept.append(l)
        # sidnummer: ensam siffra överst eller nederst
        kept.sort(key=lambda l:(l.bottom,l.x0))
        while kept and PAGENO.match(kept[-1].text.strip()) and (len(kept)<2 or kept[-1].bottom-kept[-2].bottom>S*1.2 or kept[-1].bottom>p['h']*0.88):margin.append(kept.pop())
        while kept and PAGENO.match(kept[0].text.strip()) and kept[0].bottom<p['h']*0.12:margin.append(kept.pop(0))
        prev=None
        for l in kept:
            l.gap=(l.top-prev.bottom) if prev is not None and l.bottom-prev.bottom>1 else (prev.gap if prev is not None else 99)
            if prev is None or l.bottom-prev.bottom>1:prev=l
        out.append({'n':p['n'],'L':L,'R':R,'lines':kept,'h':p['h'],'images':p['images']})
    return out,margin
if __name__=='__main__':
    d=extract(sys.argv[1]);pages,margin=clean_pages(d)
    print('S',d['S'],'MARGIN:',' / '.join(l.text for l in margin)[:600])
    for p in pages:
        print('== page',p['n'],'L',p['L'],'R',round(p['R']),'img',len(p['images']))
        for l in p['lines']:print('%4.0f %+4.0f %4.0f %s%-4s g%-3.0f| %s'%(l.bottom,l.x0-p['L'],l.x1-p['R'],l.style,l.size,l.gap,l.text[:120]))
