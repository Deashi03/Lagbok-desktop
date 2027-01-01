"""Fullständighet: varje ord i PDF:ens textspalt ska finnas i den tolkade texten, i samma ordning."""
import sys,re,json,difflib
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from pdfparse import extract
from structure import clean_pages
SH='\u00ad'
def toks(t):
    t=t.replace(SH,'')
    return re.findall(r'[0-9A-Za-zÅÄÖåäöéüÉ]+',t)
def source_tokens(path):
    raw=extract(path);pages,margin=clean_pages(raw);out=[]
    for p in pages:
        for l in p['lines']:out.append(l.text)
    return out
def flat(o):
    parts=[o['title'],o['decided'],o['preamble']]+o.get('notes',[])
    for ch in o['chapters']:
        parts.append(ch['number']+' kap. '+ch['title'])
        for it in ch['items']:
            parts.append((it.get('number','')+' § ' if it['type']=='para' else '')+it['text']+' '+(it.get('amendedBy') or ''))
    parts+=o['transitions']+o['signature']
    for a in o['appendix']:parts+=[a['title'],a['text']]
    return ' '.join(parts)
def check(path,o,show=12):
    src=''.join(toks(' '.join(source_tokens(path)))).lower()
    out=''.join(toks(flat(o))).lower()
    # jämför teckenströmmar (avstavning påverkar inte)
    sm=difflib.SequenceMatcher(None,src,out,autojunk=False)
    missing=[];extra=[]
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag in('delete','replace') and i2-i1>0:missing.append(src[max(0,i1-25):i1]+'[['+src[i1:i2][:200]+']]'+src[i2:i2+15])
        if tag in('insert','replace') and j2-j1>0:extra.append(out[max(0,j1-25):j1]+'{{'+out[j1:j2][:200]+'}}')
    return missing,extra,len(src)
if __name__=='__main__':
    o=json.load(open(sys.argv[2]));m,e,n=check(sys.argv[1],o)
    print('src',n,'missing',len(m),'extra',len(e))
    for x in m[:30]:print('  -',x)
    for x in e[:30]:print('  +',x)
