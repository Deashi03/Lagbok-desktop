"""Bygger en föreskrift (Lagbokens JSON-form) ur en PDF."""
import re,sys,json,collections,os,glob
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pdfparse import extract
from structure import clean_pages,PARA,KAP,LIST
SH='\u00ad'
def fold(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
_vocab=None
def vocab():
    global _vocab
    if _vocab is None:
        _vocab=set()
        for f in glob.glob('/home/user/Lagbok/data/index/terms/*.json'):
            try:_vocab.update(json.load(open(f)).keys())
            except Exception:pass
        extra='/tmp/work/vocab_extra.txt'
        if os.path.exists(extra):_vocab.update(fold(w) for w in open(extra,encoding='utf-8').read().split())
    return _vocab
HYPH_LOG=[]
KEEPH={'id-kort','id-mössa','mc-skydd','it-stöd','id-väst','id-halsduk','id-armbindel','id-ärmar','mc-jacka','e-legitimation','e-post','it-system','it-säkerhet','id-handling','id-handlingar','oc-spray','tv-apparat','eu-stat','a-kassa','x-ray','u-nummer','dna-analys','dna-prov','ees-stat','eu-rätt','eu-domstolen'}
KEEP_NEXT=re.compile(r'^(?:och|eller|samt|respektive|resp\.|till|som|och/eller|men|,|–)\b')
def join(a,b):
    """Foga ihop två rader; avstavning tas bort."""
    a=a.rstrip();b=b.lstrip()
    if not a:return b
    if not b:return a
    if re.search(r'\s*'+SH+r'\s*$',a):
        a2=re.sub(r'\s*'+SH+r'\s*$','',a)
        if a2[-1:].isdigit() and b[:1].isdigit():return a2+'-'+b
        if a2[-1:]=='-':return a2+b
        if KEEP_NEXT.match(b):return a2+'- '+b
        if re.match(r'[A-ZÅÄÖ]',b) and re.search(r'[a-zåäö]$',a2):return a2+'-'+b
        m=re.search(r'([A-Za-zÅÄÖåäöé]+)$',a2);m2=re.match(r'[A-Za-zÅÄÖåäöé]+',b)
        if m and m2:
            if m.group(1).isupper() and len(m.group(1))>1:return a2+'-'+b
            if (m.group(1)+'-'+m2.group(0)).lower() in KEEPH:return a2+'-'+b
            if fold(m.group(1)+m2.group(0)) not in vocab():SH_LOG.append(m.group(1)+'|'+m2.group(0))
        return a2+b
    m=re.search(r'([A-Za-zÅÄÖåäöéü0-9]+)-$',a)
    if m and re.match(r'[a-zåäö]',b) and not KEEP_NEXT.match(b):
        w1=m.group(1);w2=re.match(r'[a-zåäöé]+',b).group(0)
        if w1.isupper() and len(w1)>1 or w1[-1].isdigit():
            return a+b
        if (w1+'-'+w2).lower() in KEEPH:return a+b
        joined=fold(w1+w2)
        if joined in vocab():return a[:-1]+b
        HYPH_LOG.append((w1,w2,'JOIN?'))
        return a[:-1]+b
    if m and re.match(r'[A-ZÅÄÖ0-9]',b):return a+b
    return a+' '+b
SH_LOG=[]
def norm(t):
    t=t.replace(SH,'-')
    t=re.sub(r'[ \t]+',' ',t)
    t=re.sub(r' ([,.;:)])',r'\1',t)
    t=re.sub(r'(\d) ?§ ?§',r'\1 §§',t)
    t=re.sub(r'(\d)§',r'\1 §',t)
    return t.strip()
def rows_of(lines):
    rows=[]
    for l in lines:
        if rows and abs(rows[-1][0].bottom-l.bottom)<=1.5:rows[-1].append(l)
        else:rows.append([l])
    for r in rows:r.sort(key=lambda l:l.x0)
    return rows
def is_sup_start(t):return bool(re.match(r'^[⁰¹²³⁴⁵⁶⁷⁸⁹]+',t))
def split_footnotes(page,S):
    """Fotnoter står sist på sidan med mindre stil och inleds med upphöjd siffra."""
    lines=page['lines'];rows=rows_of(lines);start=None
    for i in range(len(rows)-1,-1,-1):
        r=rows[i]
        if all(l.size<=S-0.4 for l in r):
            if is_sup_start(r[0].text):start=i
            continue
        break
    if start is None:return {}
    # allt från start till slutet ska vara liten stil
    fn={};cur=None
    for r in rows[start:]:
        t=' '.join(l.text for l in r)
        m=re.match(r'^([⁰¹²³⁴⁵⁶⁷⁸⁹]+)\s*(.*)$',t)
        if m:
            cur=m.group(1);fn[cur]=m.group(2)
        elif cur:fn[cur]=join(fn[cur],t)
    keep=[l for r in rows[:start] for l in r]
    page['lines']=keep
    out={}
    for k,v in fn.items():
        FN.append((k,norm(v)));tok='\u27e6%d\u27e7'%(len(FN)-1)
        for l in keep:
            if k in l.text:
                l.text=re.sub(r'(?<![⁰¹²³⁴⁵⁶⁷⁸⁹])'+k+r'(?![⁰¹²³⁴⁵⁶⁷⁸⁹])',tok,l.text)
        out[tok]=norm(v)
    return out
FN=[]
NOISE=re.compile(r'^(?:Rubrikens lydelse|Ny rubrik|Senaste lydelse|Bilagans lydelse|Ändringar har markerats|Rubriken har)',re.I)
def resolve_fn(text,collect):
    def rep(m):
        k,v=FN[int(m.group(1))]
        if NOISE.match(v):return ''
        collect.append(k+' '+v);return k
    return re.sub(r'\u27e6(\d+)\u27e7',rep,text)
class Doc:
    def __init__(s):
        s.title='';s.decided='';s.preamble='';s.chapters=[{'number':'0','title':'','items':[]}]
        s.transitions=[];s.appendix=[];s.footnotes={};s.margin=[];s.notes=[];s.signature=[]
END=re.compile(r'^(?:Dessa|Denna|Detta|Dessa allmänna råd|Föreskrifterna|Författningen)\b.{0,80}?\b(?:träder i ?kraft|gäller från och med|ska tillämpas från|tillämpas från och med)|^\d\.\s+(?:Dessa|Denna|Detta) (?:föreskrifter|föreskrift|författning|allmänna råd).{0,80}träder i ?kraft|^Ikraftträdande',re.I)
SIGN=re.compile(r'^(?:På\s+\S+\s+vägnar|RIKSPOLISSTYRELSEN|POLISMYNDIGHETEN|SÄKERHETSPOLISEN|ÅKLAGARMYNDIGHETEN)\b|^[A-ZÅÄÖ][A-ZÅÄÖ\-]+(?: [A-ZÅÄÖ][A-ZÅÄÖ\-]+){1,3}$')
BIL=re.compile(r'^Bilaga(?:\s+\d+|\s+[A-Z])?\b(?!\s+(?:till|och)\b.*\bska\b)',re.I)
ADV=re.compile(r'^Allmän(?:na|t) råd:?(?:\s+till\s+.*)?$')
IDLINE=re.compile(r'^((?:ÅFS|PMFS|RPSFS|RÅFS)\s?\d{4}:\d+)\s*(.*)$')
AMEND=re.compile(r'\s*\(?((?:ÅFS|PMFS|RPSFS)\s?\d{4}:\d+)\)?\.?$')
def build(path,opts=None):
    opts=opts or {}
    global OPTS;OPTS=opts
    raw=extract(path,seg_gap=opts.get('seg_gap',13));S=raw['S']
    pages,margin=clean_pages(raw)
    d=Doc();d.margin=[l.text for l in margin];d.S=S
    FN.clear()
    for p in pages:
        fn=split_footnotes(p,S)
        d.footnotes.update(fn)
    # --- ström av rader
    stream=[]
    for p in pages:
        first=True
        for r in rows_of(p['lines']):
            for l in r:
                l.rel=l.x0-p['L'];l.rend=p['R']-l.x1;l.first=first;l.row=r
            stream.append(r);first=False
    st={'mode':'head','item':None,'adv':None,'advbase':0,'paras':None,'prev':None,'list_rel':None,'chapter':d.chapters[0],'pend_head':[],'trans':None,'app':None}
    def heading_level(l):
        return (l.size,l.style)
    def flush_heading():
        pass
    def cur_paras():
        return st['paras']
    def new_par(text):
        st['paras'].append(text)
    def cont(text):
        if not st['paras']:st['paras'].append(text)
        else:st['paras'][-1]=join(st['paras'][-1],text)
    def start_item(number,text,unnumbered=False):
        it={'type':'para','number':number,'paras':[],'advice':[]}
        if unnumbered:it['unnumbered']=True
        st['chapter']['items'].append(it);st['item']=it;st['paras']=it['paras'];st['mode']='body';st['adv']=None;st['tabs']=None
        if text:it['paras'].append(text)
        return it
    def start_trans(sid,text):
        t={'sfs':re.sub(r'\s+',' ',sid),'paras':[text] if text else []}
        d.transitions.append(t);st['paras']=t['paras']
    title_lines=[];head_done=False;pre=[]
    i=0;n=len(stream)
    prev=None
    def line_text(r):
        return ' '.join(l.text for l in r)
    while i<n:
        r=stream[i];l=r[0];t=line_text(r).strip();i+=1
        tn=re.sub(r'\s*'+SH+r'\s*$','',t).replace(SH,'');tj=t
        if not tn:continue
        if re.search(r'\.{6,}\s*\d*$',tn) or re.search(r'(?:\. ){6,}\d*$',tn):continue
        # ---------- huvud (första sidan)
        if st['mode']=='head':
            if re.match(r'^(ISSN|Utgivare|Ansvarig utgivare)',tn):continue
            if l.size>=S+1.4 and not PARA.match(tn) and not (title_lines and l.style=='B' and l.size<S+2.2 and 'Sammanställd' in title_lines[0]):
                title_lines.append(tj);continue
            if re.match(r'^(beslutade|beslutad|utfärdade|utfärdad|meddelade|beslutat) den',tn,re.I):
                d.decided=tn;continue
            if re.match(r'^Konsoliderad version',tn) or re.match(r'^(Senast ändrad|Ändrad)\b',tn):
                d.notes.append(tn);continue
            if title_lines:
                import functools
                d.title=norm(functools.reduce(join,title_lines))
                d.title=re.sub(r'^(?:Rikspolisstyrelsens|Polismyndighetens|Åklagarmyndighetens) författningssamling\s*','',d.title)
                d.title=re.sub(r'^(?:RPSFS|PMFS|ÅFS) \d{4}:\d+\s*','',d.title)
                if d.title.startswith('Sammanställd version'):
                    # informationsversion: hoppa över inledningen fram till författningstexten
                    while i<n:
                        x=line_text(stream[i-1]).strip()
                        if re.match(r'^Författningsbestämmelser$',x) or PARA.match(x) or (KAP.match(x) and stream[i-1][0].style=='B') or (stream[i-1][0].style=='B' and not re.match(r'^Revideringshistorik',x)):break
                        if re.search(r'(PMFS|RPSFS) \d{4}:\d+',x):d.notes.append(' '.join(y.text for y in stream[i-1]))
                        i+=1
                    r=stream[i-1];l=r[0];t=line_text(r).strip();tn=t.replace(SH,'');tj=t
                    st['mode']='body'
                    if re.match(r'^Författningsbestämmelser$',tn):continue
                else:
                    st['mode']='pre'
            else:
                continue
        # ---------- slut: ikraftträdande, underskrift, bilagor
        if st['mode'] not in('app',) and BIL.match(tn) and (l.style in('B','BI','I') or l.rend<5 or len(tn)<12) and not PARA.match(tn) and st['mode'] in('trans','sign','body','advice','pre'):
            if st['mode'] in('trans','sign') or opts.get('bilaga_anywhere') or l.first:
                st['mode']='app';d.appendix.append({'title':tn,'paras':[]});st['paras']=d.appendix[-1]['paras'];prev=l;st['prev_t']=tn;continue
        if st['mode'] in('body','advice','pre') and END.match(tn) and not PARA.match(tn) and l.style in('R','M'):
            st['mode']='trans';start_trans(st.pop('pend_id',''),tj);prev=l;st['prev_t']=tn;continue
        if st['mode']=='trans':
            mi=IDLINE.match(tn)
            if mi and (END.match(mi.group(2).strip()) or (not mi.group(2).strip() and l.gap>S*0.45)):
                start_trans(mi.group(1),mi.group(2).strip());prev=l;st['prev_t']=tn;continue
            if re.match(r'^\(.{3,60}\)$',tn) and l.gap>S*0.9:st['mode']='sign';d.signature.append(tn);prev=l;continue
            if SIGN.match(tn):st['mode']='sign';d.signature.append(tn);prev=l;continue
            if l.style in('B','BI') and not END.match(tn):
                start_trans('',tj);prev=l;st['prev_t']=tn;continue
            newp=is_new_par(l,prev,tn,st,S)
            (new_par if newp else cont)(tj);prev=l;st['prev_t']=tn;continue
        if st['mode']=='sign':
            mi=IDLINE.match(tn)
            if mi and (END.match(mi.group(2).strip()) or not mi.group(2).strip()):
                st['mode']='trans';start_trans(mi.group(1),mi.group(2).strip());prev=l;st['prev_t']=tn;continue
            if END.match(tn) and l.style in('R','M'):
                st['mode']='trans';start_trans('',tj);prev=l;st['prev_t']=tn;continue
            if BIL.match(re.sub(r'[\u27e6\u27e7\d⁰¹²³⁴⁵⁶⁷⁸⁹]+$','',tn).strip()) and len(tn)<40:
                st['mode']='app';d.appendix.append({'title':tn,'paras':[]});st['paras']=d.appendix[-1]['paras'];prev=l;st['prev_t']=tn;continue
            d.signature.append(tn);prev=l;continue
        if st['mode']=='app':
            if BIL.match(tn) and (l.style in('B','BI','I') or l.rend<5 or len(tn)<12) and (l.first or l.gap>S):
                d.appendix.append({'title':tn,'paras':[]});st['paras']=d.appendix[-1]['paras'];prev=l;st['prev_t']=tn;continue
            if len(r)>1:
                new_par(' | '.join(x.text for x in r));prev=l;st['prev_t']=tn;st['tbl']=True;continue
            if l.style in('B','BI') :
                if prev is not None and prev.style==l.style and prev.size==l.size and l.gap<S*0.6 and st['paras'] and st.get('prev_head'):cont(tn)
                else:new_par(tn)
                st['prev_head']=True;prev=l;st['prev_t']=tn;continue
            newp=st.get('prev_head') or st.get('tbl') or is_new_par(l,prev,tn,st,S)
            st['prev_head']=False;st['tbl']=False
            (new_par if newp else cont)(tj);prev=l;st['prev_t']=tn;continue
        # ---------- kapitelrubrik
        mk=KAP.match(tn)
        if mk and l.style in('B','BI') and len(r)==1 and not re.match(r'\d',mk.group(3).strip()):
            title=mk.group(3).strip()
            while i<n and stream[i][0].style==l.style and stream[i][0].size==l.size and stream[i][0].gap<S*0.7 and not PARA.match(line_text(stream[i])):
                title=join(title,line_text(stream[i]).strip());i+=1
            num=mk.group(1)+(' '+mk.group(2) if mk.group(2) else '')
            ch={'number':num,'title':norm(title),'items':[]}
            if d.chapters[-1]['number']=='0' and not d.chapters[-1]['items']:d.chapters[-1]=ch
            else:d.chapters.append(ch)
            st['chapter']=ch;st['item']=None;st['mode']='body' ;st['paras']=None;prev=l;st['prev_t']=tn;continue
        # ---------- allmänna råd
        if ADV.match(tn) and len(r)==1 and len(tn)<60:
            if st['item'] is None:start_item('',None,unnumbered=True)
            st['mode']='advice';st['advbase']=l.rel;st['item']['advice'].append([]) ;st['paras']=st['item']['advice'][-1]
            st['item'].setdefault('advhead',[]).append(tn.rstrip(':') if tn.rstrip(':') in('Allmänna råd','Allmänt råd') else 'Allmänna råd')
            if tn.strip(':') not in('Allmänna råd','Allmänt råd'):st['paras'].append(tn)
            prev=l;st['prev_t']=tn;st['advhead']=True;continue
        # ---------- rubrik
        if l.style in('B','BI','I') and len(r)==1 and not PARA.match(tn) and not AMEND.fullmatch(tn) and is_heading(l,tn,S,st,prev):
            text=tn;lv=heading_level(l)
            while i<n and len(stream[i])==1 and stream[i][0].style==l.style and stream[i][0].size==l.size and stream[i][0].gap<S*0.7 and not stream[i][0].first and not PARA.match(line_text(stream[i])) and not ADV.match(line_text(stream[i]).strip()):
                text=join(text,line_text(stream[i]).strip());i+=1
            st['chapter']['items'].append({'type':'heading','text':norm(text),'lv':lv})
            st['item']=None;st['paras']=None;st['mode']='body' if st['mode']!='pre' else 'pre';prev=l;st['prev_t']=tn
            if st['mode']=='pre':st['mode']='body'
            continue
        # ---------- paragraf
        mp=PARA.match(tn)
        if mp and l.rel<14 and (st['mode']!='advice' or l.rel<st['advbase']-3 or st['advbase']<4):
            num=mp.group(1)+(' '+mp.group(2) if mp.group(2) else '')
            # hänvisning i löptext ("… enligt\n5 § ska …") är ingen ny paragraf: kräver att numret följer på förra
            rest=tn[mp.end():].strip()
            pt=st.get('prev_t','').rstrip()
            gap_ok=l.gap>S*0.45 or prev is None or (l.first and (not pt or re.search(r'[.:;!?)”"⁰¹²³⁴⁵⁶⁷⁸⁹]$',pt) or prev.style!='R')) or st['mode']=='pre' or prev.style in('B','BI','I')
            rep=bool(re.match(r'(?:har upphävts|har upphört|är upphävd|upphävd|har utgått|upphör)',rest,re.I))
            rest_ok=(not rest) or re.match(r'[A-ZÅÄÖÉ0-9”"(\[]',rest) or opts.get('lower_para') or rep
            if plausible_next(st,num,tn,prev,l,S) and gap_ok and rest_ok:
                it=start_item(num,tj[mp.end():].strip() if tj.startswith(tn[:mp.end()]) else tn[mp.end():].strip())
                if rep:it['repealed']=True
                prev=l;st['prev_t']=tn;st['list_rel']=None;continue
        # ---------- ingress
        if st['mode']=='pre':
            pre.append(tj) if not pre or (is_new_par(l,prev,tn,st,S) and False) else pre.__setitem__(-1,join(pre[-1],tj))
            prev=l;st['prev_t']=tn;continue
        # ---------- ändringsmarkering på egen rad
        ma=IDLINE.match(tn)
        if ma and not ma.group(2).strip() and i<n and END.match(line_text(stream[i]).strip()):
            st['mode']='trans';start_trans(ma.group(1),'');prev=l;st['prev_t']=tn;continue
        if ma and END.match(ma.group(2).strip()):
            st['mode']='trans';start_trans(ma.group(1),ma.group(2).strip());prev=l;st['prev_t']=tn;continue
        # ---------- brödtext
        if st['mode']=='advice' and st['advbase']>=4 and l.rel<st['advbase']-4 and not st.get('advhead'):
            # tillbaka i föreskriftstexten (stycke efter allmänna råd)
            st['mode']='body';st['paras']=st['item']['paras'];st['item'].setdefault('after_advice',True)
            new_par('\u2063'+tn);prev=l;st['prev_t']=tn;continue
        if st['item'] is None:
            start_item('',None,unnumbered=True)
        if len(r)>1:
            # tabell-/definitionsrad
            cells=[x.text for x in r]
            last=st['paras'][-1] if st['paras'] else ''
            if last.startswith('\u2062') and st.get('tabs') and len(st['tabs'])==len(r) and all(abs(a-x.x0)<3 for a,x in zip(st['tabs'],r)) and not l.first and l.gap<S*0.42:
                old=last[1:].split(' \u2062 ')
                st['paras'][-1]='\u2062'+' \u2062 '.join(join(o,c) for o,c in zip(old,cells))
            else:
                first=next((x for x in st['paras'] if x.startswith('\u2062')),None)
                if not (l.first and first is not None and first=='\u2062'+' \u2062 '.join(cells)):
                    new_par('\u2062'+' \u2062 '.join(cells))
            st['tabs']=[x.x0 for x in r];prev=l;st['prev_t']=tn;st['advhead']=False;continue
        if st['paras'] and st['paras'][-1].startswith('\u2062') and st.get('tabs') and len(st['tabs'])>1 and abs(l.x0-st['tabs'][-1])<3 and l.gap<S*0.8:
            cont(tj);prev=l;st['prev_t']=tn;continue
        if st.get('tabs') and len(st['tabs'])==2 and st['paras'] and any('\u2062' in x for x in st['paras']):
            T=st['tabs'][-1];ws=sorted(l.words,key=lambda w:w['x0'])
            k=[j for j,w in enumerate(ws) if j>0 and abs(w['x0']-T)<2.5 and ws[j-1]['x1']<T-2]
            if k and l.rel<st['tabs'][0]-l.x0+l.rel+6:
                from pdfparse import seg_text
                new_par('\u2062'+seg_text(ws[:k[0]])+' \u2062 '+seg_text(ws[k[0]:]));prev=l;st['prev_t']=tn;continue
        newp=st.get('advhead') or is_new_par(l,prev,tn,st,S)
        st['advhead']=False
        (new_par if newp else cont)(tj)
        prev=l;st['prev_t']=tn
    d.preamble=norm(' '.join(pre)) if len(pre)<=1 else '\n\n'.join(norm(x) for x in pre)
    return d
OPTS={}
def plausible_next(st,num,tn,prev,l,S):
    items=[it for it in st['chapter']['items'] if it['type']=='para' and it['number']]
    if not items:
        return num=='1' or (st['chapter']['number']!='0' and int(re.match(r'\d+',num).group(0))<=3) or OPTS.get('any_first')
    last=items[-1]['number']
    def val(x):
        m=re.match(r'(\d+)(?: ([a-z]))?',x);return int(m.group(1))*30+(ord(m.group(2))-96 if m.group(2) else 0)
    v,lv=val(num),val(last)
    if v>lv and v-lv<=30*3:return True
    return False
def is_heading(l,tn,S,st,prev):
    if re.match(r'Upphävd\b',tn):return False
    if l.style=='I':
        if tn.endswith(('.',',',';')) and not tn.endswith('m.m.'):return False
        if l.rend<15:return False
        if prev is not None and not l.first and l.gap<S*0.45:return False
        return True
    if st['mode']=='advice' and l.size<=S and l.rel>=st['advbase']-2 and st['advbase']>=4:
        return False
    return True
def is_new_par(l,prev,tn,st,S):
    if prev is None:return True
    if not st['paras']:return True
    if LIST.match(tn):
        st['list_rel']=l.rel;return True
    pt=st.get('prev_t','').rstrip()
    base=st['advbase'] if st['mode']=='advice' else 0
    gapbig=(not l.first) and l.gap>S*0.75
    if gapbig:return True
    terminal=bool(re.search(r'[.:;!?][⁰¹²³⁴⁵⁶⁷⁸⁹]*$|[.:;!?][”"»)][⁰¹²³⁴⁵⁶⁷⁸⁹]*$',pt)) and not re.search(r'\b(?:t\.ex|bl\.a|m\.m|d\.v\.s|s\.k|jfr|kap|st|p|nr|resp|m\.fl|o\.d|o\.s\.v|dvs|ca|f|ff)\.$',pt)
    prevshort=prev.rend>18
    indent=l.rel-base
    if l.first:
        # ny sida: nytt stycke om raden är indragen och förra slutade med punkt
        return indent>=5 and terminal
    if indent>=5 and prev.rel-base<indent-3 and (terminal or prevshort):return True
    if indent>=5 and abs(prev.rel-l.rel)<3 and terminal and prevshort and not LIST.match(st['paras'][-1]):return True
    if indent>=5 and LIST.match(st['paras'][-1]) and st.get('list_rel') is not None and abs(l.rel-st['list_rel'])<2.5 and terminal:return True
    return False
def finish(d):
    """Sätt samman stycken, fotnoter och allmänna råd till Lagbokens form."""
    def fnotes(text):
        used=[k for k in d.footnotes if k in text]
        return used
    d.title=re.sub(r'\s*[⁰¹²³⁴⁵⁶⁷⁸⁹]+$','',d.title.strip()).rstrip(';').strip()
    pending_fn=[];tn=[]
    allowed=set(re.sub(r'\s+',' ',t['sfs']) for t in d.transitions if t['sfs'])|set(x for nt in d.notes for x in re.findall(r'(?:ÅFS|PMFS|RPSFS) \d{4}:\d+',nt))
    d.transitions=[t for t in d.transitions if t['sfs'] or not re.match(r'^Ikraftträdande(?:bestämmelser)?:?$',' '.join(t['paras']).strip())]
    d.title=resolve_fn(d.title,tn);d.preamble=resolve_fn(d.preamble,tn)
    d.notes=d.notes+[re.sub(r'^[⁰¹²³⁴⁵⁶⁷⁸⁹]+ ','',x) for x in tn]
    out={'title':d.title,'decided':d.decided,'preamble':d.preamble,'notes':d.notes,'chapters':[],'transitions':[],'appendix':'','footnotes':d.footnotes}
    for ch in d.chapters:
        items=[]
        for it in ch['items']:
            if it['type']=='heading':
                items.append({'type':'heading','text':resolve_fn(it['text'],pending_fn),'editorial':False,'_lv':'%s%s'%(it['lv'][1],it['lv'][0])});continue
            marks=[]
            def strip(p):
                p=fmt(p)
                if it.get('repealed'):return p[:1].upper()+p[1:]
                while True:
                    m=MARK.search(p)
                    if not m or re.sub(r'\s+',' ',m.group(1)) not in allowed:break
                    marks.append(re.sub(r'\s+',' ',m.group(1)));p=p[:m.start()].rstrip()
                return p
            paras=[strip(p) for p in it['paras']]
            text='\n\n'.join(p for p in paras if p)
            for ai,adv in enumerate(it['advice']):
                a='\n\n'.join(x for x in (strip(p) for p in adv if p) if x)
                text=(text+'\n\n' if text else '')+it['advhead'][ai]+'\n\n'+a
            col=pending_fn[:];pending_fn.clear()
            text=resolve_fn(text,col)
            for c in col:text+='\n\n'+c
            o={'type':'para','number':it['number'],'text':text}
            if it.get('repealed'):o['repealed']=True
            if it.get('unnumbered'):o['unnumbered']=True
            if marks:
                key=lambda s:tuple(int(x) for x in re.findall(r'\d+',s))
                o['amendedBy']=sorted(marks,key=key)[-1]
            if it.get('after_advice'):o['_after_advice']=True
            items.append(o)
        # Ett allmänt råd med egen rubrik: etiketten flyttas till texten under rubriken.
        for i,x in enumerate(items):
            if x['type']=='para' and re.search(r'\n\nAllmän(?:na|t) råd\s*$',x['text']):
                j=i+1
                while j<len(items) and items[j]['type']=='heading':j+=1
                if j<len(items) and j>i+1 and items[j].get('unnumbered') and not re.match(r'Allmän(?:na|t) råd',items[j]['text']):
                    m=re.search(r'\n\n(Allmän(?:na|t) råd)\s*$',x['text']);x['text']=x['text'][:m.start()];items[j]['text']=m.group(1)+'\n\n'+items[j]['text']
        # Ett allmänt råd som fortsätter under en egen rubrik behåller sin etikett.
        last=None
        for x in items:
            if x['type']!='para':continue
            if x.get('unnumbered') and last is not None and not last.get('unnumbered') and not re.match(r'Allmän(?:na|t) råd',x['text']):
                m=re.findall(r'(?m)^(Allmän(?:na|t) råd)$',last['text'])
                if m:x['text']=m[-1]+'\n\n'+x['text']
            last=x
        # Onumrerade stycken som följer direkt efter ett annat onumrerat stycke under samma rubrik slås ihop.
        merged=[]
        for x in items:
            if x['type']=='para' and x.get('unnumbered') and merged and merged[-1]['type']=='para' and merged[-1].get('unnumbered'):
                merged[-1]['text']+='\n\n'+x['text'];continue
            merged.append(x)
        items=merged
        out['chapters'].append({'number':ch['number'],'title':ch['title'],'items':items})
    def withfn(text):
        col=[];text=resolve_fn(text,col)
        return text+''.join('\n\n'+c for c in col)
    out['transitions']=[{'sfs':t['sfs'],'text':withfn('\n\n'.join(fmt(p) for p in t['paras']))} for t in d.transitions]
    out['appendix']=[{'title':resolve_fn(a['title'],pending_fn),'text':withfn('\n\n'.join(fmt(p) for p in a['paras']))} for a in d.appendix]
    out['signature']=d.signature
    return out
MARK=re.compile(r'\s*\(?((?:ÅFS|PMFS|RPSFS)\s\d{4}:\d+)\)?\.?$')
def fmt(p):
    if p.startswith('\u2062'):
        cells=[norm(c) for c in p[1:].split('\u2062')]
        return '\n'.join(c for c in cells if c)
    return norm(p.replace('\u2063',''))
def dump(o,fh=sys.stdout):
    w=lambda s='':print(s,file=fh)
    w('TITLE: '+o['title']);w('DECIDED: '+o['decided']);w('NOTES: '+' / '.join(o['notes']));w('PREAMBLE: '+o['preamble']);w()
    for ch in o['chapters']:
        w('######## KAP %s %s'%(ch['number'],ch['title']))
        for it in ch['items']:
            if it['type']=='heading':w();w('## [%s] %s'%(it['_lv'],it['text']));continue
            w('§ %s%s%s'%(it['number'] or '(onumrerad)',' {'+it['amendedBy']+'}' if it.get('amendedBy') else '',' [STYCKE EFTER AR]' if it.get('_after_advice') else ''))
            for p in it['text'].split('\n\n'):w('    '+p.replace('\n','\n      ¦ '))
    for t in o['transitions']:
        w();w('---- IKRAFT:');[w('    '+p) for p in t.split('\n\n')]
    w('SIGN: '+' / '.join(o['signature']))
    for a in o['appendix']:
        w();w('==== %s'%a['title']);[w('    '+p) for p in a['text'].split('\n\n')]
    if o['footnotes']:w();w('FOTNOTER: '+json.dumps(o['footnotes'],ensure_ascii=False))
if __name__=='__main__':
    d=build(sys.argv[1]);o=finish(d);dump(o)
    print('MARGIN:',' / '.join(d.margin)[:300])
