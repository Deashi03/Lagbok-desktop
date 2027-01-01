"""Bilagorna i PMFS 2017:10: tvåspaltig uppställning (etikett + text) -> text."""
import re,sys,collections
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import build
pages=[];cur=None
import os
SRC=os.environ.get('APP_SRC','/tmp/work/l1710b.txt');HDR=os.environ.get('APP_HDR','PMFS 2017:10');START=int(os.environ.get('APP_START','0'))
for l in open(SRC,encoding='utf-8'):
    m=re.match(r'=== page (\d+)',l)
    if m:cur=[];pages.append((int(m[1]),cur));continue
    y,x0,x1=map(float,l[:17].split());f=l[19:47].strip();t=l.split('| ',1)[1].rstrip('\n').strip()
    cur.append((y,x0,x1,f,t))
out=[]   # list of [kind,text]; kind: 'app','head','p'
def new(kind,t):out.append([kind,t])
def cont(t):out[-1][1]=build.join(out[-1][1],t)
for pg,ls in pages:
    if pg<START:continue
    base=56 if pg%2 else 119
    body=[]
    for y,x0,x1,f,t in ls:
        d=x0-base
        mb=re.fullmatch(r'(Bilaga \d+)(?: '+re.escape(HDR)+')?',t)
        if mb and y<56 and d>200:
            body.append((y,0,40,'Times-Bold',mb[1]));continue
        if d<-20 or d>320:continue
        t=re.sub(r'\s*'+re.escape(HDR)+r'\s*',' ',t).strip() if y<56 and t!=HDR else t
        if re.fullmatch(r'\d+',t) and y>590:continue
        if t in('Bilagor',) or t.startswith('Elanders'):continue
        if d>250 and t==HDR:continue
        m=re.match(r'(Ämne|Innehåll|Mål|Genomförande|Beräknad tid) (.+)',t)
        if m and abs(d)<2 and x1-base>150:
            body.append((y,d,40,'Times-Bold',m[1]));body.append((y,70,x1-base,f,m[2]));continue
        body.append((y,d,x1-base,f,t))
    rc=collections.Counter(round(d) for y,d,x1,f,t in body if d>=60)
    # kolumnbas: vanligaste högerläget
    rb=rc.most_common(1)[0][0] if rc else 87
    rows=collections.OrderedDict()
    for y,d,x1,f,t in body:rows.setdefault(y,[]).append((d,x1,f,t))
    prevy=None;prevside=None
    for y,segs in rows.items():
        left=[s for s in segs if s[0]<60];right=[s for s in segs if s[0]>=60]
        gap=(y-prevy) if prevy is not None else 0
        if left:
            d,x1,f,t=left[0]
            if len(left)>1:t=' '.join(s[3] for s in left)
            bold='Bold' in f
            if not bold and right and x1<85 and re.match(r'[A-ZÅÄÖ]',t) and len(t)<30:bold=True
            glue=out and out[-1][0] in('p','rp','lab') and (out[-1][1].rstrip().endswith('-') and not re.match(r'–\s',t) or re.match(r'[a-zåäö]',t) and not re.search(r'[.:;]$',out[-1][1].rstrip()) and (gap<14))
            if glue and not right:
                cont(t);prevy=y;prevside='L';continue
            if bold and re.match(r'Bilaga \d+',t):new('app',t);side='L'
            elif bold and right:
                rt=' '.join(s[3] for s in right);rbold='Bold' in right[0][2]
                new('lab',t+': '+rt);side='R'
            elif bold:
                if out and out[-1][0]=='app' and re.fullmatch(r'Bilaga \d+',out[-1][1]):out[-1][1]+=' – '+t
                elif out and out[-1][0] in('head','app') and gap<14 and prevside=='L':out[-1][1]+=' '+t
                else:new('head',t)
                side='L'
            else:
                if right:t=t+' '+' '.join(s[3] for s in right)
                isnew=(prevside!='L' or gap>14 or 8<=d<=11 and not out[-1][1].rstrip().endswith('-') or re.match(r'(–|\d+\.|[a-z]\))\s',t) or out[-1][0]!='p')
                if 'Italic' in f and d<2:new('head',t)
                elif isnew and not (d>=14 and gap<14 and prevside=='L'):new('p',t)
                else:cont(t)
                side='L'
        else:
            d,x1,f,t=right[0]
            if len(right)>1:t=' '.join(s[3] for s in right)
            ind=d-rb
            if prevy is None and out and out[-1][0] in('rp','lab') and not re.match(r'–\s',t) and not re.search(r'[.:]$',out[-1][1].rstrip()) and not (8<=ind<=12 and re.match(r'[A-ZÅÄÖ]',t)):
                cont(t);prevy=y;prevside='R';continue
            if out and out[-1][0] in('rp','lab') and prevside=='R' and 5<=ind<=13 and (out[-1][1].lstrip().startswith('–') or re.search(r': –',out[-1][1])) and not re.match(r'–\s',t) and not re.search(r'[.;]$',out[-1][1].rstrip()):
                cont(t);prevy=y;prevside='R';continue
            if out and out[-1][0] in('rp','lab') and out[-1][1].rstrip().endswith('-') and not re.match(r'–\s',t):
                cont(t);prevy=y;prevside='R';continue
            isnew=(prevside!='R' or gap>14 or (8<=ind<=12) or re.match(r'–\s',t))
            if 'Bold' in f and prevside=='R' and gap<14 and out[-1][0]=='lab':cont(t)
            elif isnew and prevside=='R' and gap<=14 or (isnew and prevside!='R' and prevy is None and out and out[-1][0] in('lab','rp')):
                # nytt stycke i högerspalten, eller fortsättning från föregående sida
                if prevy is None and not (8<=ind<=12) and not re.match(r'–\s',t) and not re.search(r'[.:]$',out[-1][1]):cont(t)
                else:new('rp',t)
            elif isnew:new('rp',t)
            else:cont(t)
            side='R'
        prevy=y;prevside=side
    prevy=None

def render():
    global out
    out=[x for x in out]

    res=[];cur=None
    for k,t in out:
        t=re.sub(r'\s+',' ',t).strip()
        if k=='app':cur={'title':t,'paras':[]};res.append(cur)
        else:cur['paras'].append(t)
    return res
