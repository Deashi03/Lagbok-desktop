"""PDF -> rader -> block. Typsnittsmedveten tolkning av föreskrifter (PMFS/RPSFS/ÅFS)."""
import pdfplumber,re,collections,sys,json
SUP=str.maketrans('0123456789','⁰¹²³⁴⁵⁶⁷⁸⁹')
def style(fontname):
    f=fontname.lower()
    b='bold' in f or f.endswith('-bd') or ',bold' in f
    i='italic' in f or 'oblique' in f or f.endswith('-it') or 'boldit' in f
    return ('B' if b else '')+('I' if i else '') or 'R'
class Line:
    __slots__=('page','top','bottom','x0','x1','text','style','size','segs','gap','words','sup','rel','rend','first','row')
    def __repr__(s):return '%d %4.0f %4.0f-%4.0f %s%.1f g%.0f | %s'%(s.page,s.bottom,s.x0,s.x1,s.style,s.size,s.gap,s.text)
def body_size(pdf):
    c=collections.Counter()
    for p in pdf.pages:
        for ch in p.chars:
            if style(ch['fontname'])=='R' and ch['text'].strip():c[round(ch['size'],1)]+=1
    return c.most_common(1)[0][0] if c else 10
def words_of(page,S):
    # ett blanksteg utan bredd (kvar efter ett mjukt bindestreck mitt på raden) är inget ordmellanrum
    chars=page.chars;drop=set()
    for i,c in enumerate(chars[:-1]):
        if c['text']==' ' and abs(chars[i+1]['x0']-c['x0'])<0.35 and abs(chars[i+1]['top']-c['top'])<3 and chars[i+1]['text'].strip() and i>0 and chars[i-1]['text'].strip() and abs(chars[i-1]['x1']-c['x0'])<0.35:
            drop.add((round(c['x0'],2),round(c['top'],2)))
    if drop:page=page.filter(lambda o:not(o.get('object_type')=='char' and o.get('text')==' ' and (round(o['x0'],2),round(o['top'],2)) in drop))
    ws=page.extract_words(x_tolerance=1.6,y_tolerance=2,extra_attrs=['fontname','size'],keep_blank_chars=False)
    out=[]
    for w in ws:
        t=w['text'].replace('\u00a0',' ').strip()
        if not t:continue
        out.append({'x0':w['x0'],'x1':w['x1'],'top':w['top'],'bottom':w['bottom'],'text':t,'st':style(w['fontname']),'size':round(w['size'],1)})
    return out
def rows_of(words,S):
    """Gruppera ord till rader. Upphöjda fotnotssiffror följer raden de står på."""
    normal=[w for w in words if w['size']>=S*0.78]
    small=[w for w in words if w['size']<S*0.78]
    rows=[]
    for w in sorted(normal,key=lambda w:(w['bottom'],w['x0'])):
        for r in reversed(rows[-6:]):
            if abs(r['bottom']-w['bottom'])<=2.2:
                r['words'].append(w);break
        else:rows.append({'top':w['top'],'bottom':w['bottom'],'words':[w]})
    for w in small:
        # upphöjd: ligger inom en rads höjd (överkant) -> fotnotstecken
        best=None
        for r in rows:
            if w['bottom']<=r['bottom']+0.5 and w['bottom']>=r['top']-1 and any(abs(w['x0']-o['x1'])<4 or abs(o['x0']-w['x1'])<4 for o in r['words']):
                best=r;break
        w['sup']=True
        if best:best['words'].append(w)
        else:rows.append({'top':w['top'],'bottom':w['bottom'],'words':[w]})
    rows.sort(key=lambda r:r['bottom'])
    # ensam upphöjd siffra (fotnotstecken i rubrik) som hamnat på egen rad hör till raden under
    out=[]
    for i,r in enumerate(rows):
        if len(r['words'])==1 and re.fullmatch(r'\d{1,2}',r['words'][0]['text']) and i+1<len(rows):
            w=r['words'][0];nx=rows[i+1]
            big=max(x['size'] for x in nx['words'])
            if w['size']<=big*0.9 and nx['top']-1<=w['bottom']<=nx['bottom']-1.5 and any(abs(w['x0']-o['x1'])<5 for o in nx['words']):
                w['sup']=True;nx['words'].append(w);continue
        out.append(r)
    return out
def split_segs(ws,gap):
    ws=sorted(ws,key=lambda w:w['x0']);out=[[ws[0]]]
    for w in ws[1:]:
        if w['x0']-out[-1][-1]['x1']>gap:out.append([w])
        else:out[-1].append(w)
    return out
def seg_text(ws):
    parts=[]
    for i,w in enumerate(ws):
        t=w['text']
        if w.get('sup') and re.fullmatch(r'\d{1,2}',t):
            t=t.translate(SUP)
            if parts:parts[-1]+=t;continue
        parts.append(t)
    return ' '.join(parts)
def seg_style(ws):
    c=collections.Counter();sz=collections.Counter()
    for w in ws:
        if w.get('sup'):continue
        c[w['st']]+=len(w['text']);sz[w['size']]+=len(w['text'])
    if not c:return 'R',ws[0]['size']
    tot=sum(c.values());st=c.most_common(1)[0]
    return (st[0] if st[1]>=0.85*tot else 'M'),sz.most_common(1)[0][0]
def extract(path,seg_gap=13):
    pdf=pdfplumber.open(path);S=body_size(pdf);pages=[]
    for pi,page in enumerate(pdf.pages):
        rows=rows_of(words_of(page,S),S);lines=[];prev=None
        for r in rows:
            sgs=split_segs(r['words'],seg_gap)
            if len(sgs)>=3 and all(b[0]['x0']-a[-1]['x1']<26 for a,b in zip(sgs,sgs[1:])):
                # utjämnad rad med glesa ord, ingen tabell
                sgs=[[w for sg in sgs for w in sg]]
            for sg in sgs:
                l=Line();l.page=pi+1;l.top=min(w['top'] for w in sg if not w.get('sup')) if any(not w.get('sup') for w in sg) else r['top']
                l.bottom=r['bottom'];l.x0=sg[0]['x0'];l.x1=sg[-1]['x1'];l.text=seg_text(sg);l.style,l.size=seg_style(sg);l.words=sg;l.gap=0
                l.sup=all(w.get('sup') for w in sg)
                lines.append(l)
        pages.append({'n':pi+1,'w':float(page.width),'h':float(page.height),'lines':lines,'images':[(im['x0'],im['top'],im['x1'],im['bottom']) for im in page.images]})
    return {'S':S,'pages':pages}
if __name__=='__main__':
    d=extract(sys.argv[1])
    print('S',d['S'])
    for p in d['pages']:
        print('== page',p['n'])
        for l in p['lines']:print(l)
