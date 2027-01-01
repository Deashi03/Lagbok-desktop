"""Rader med typsnitt och läge ur en PDF (pdfplumber)."""
import pdfplumber,re,sys,collections
def page_lines(page):
    words=page.extract_words(x_tolerance=1.5,y_tolerance=2,keep_blank_chars=False,use_text_flow=False,extra_attrs=['fontname','size'])
    rows=[]
    for w in sorted(words,key=lambda w:(round(w['bottom']),w['x0'])):
        for r in rows:
            if abs(r['bottom']-w['bottom'])<=2.5 or (w['top']<r['bottom']-1 and w['bottom']>r['top']+1 and min(w['bottom'],r['bottom'])-max(w['top'],r['top'])>0.6*min(w['bottom']-w['top'],r['bottom']-r['top'])):
                r['words'].append(w);r['top']=min(r['top'],w['top']);r['bottom']=max(r['bottom'],w['bottom']);break
        else:rows.append({'top':w['top'],'bottom':w['bottom'],'words':[w]})
    rows.sort(key=lambda r:r['bottom'])
    return rows
def segs(row,gap=14):
    """Dela en rad i segment vid stora mellanrum (marginalanteckningar, tabellkolumner)."""
    ws=sorted(row['words'],key=lambda w:w['x0']);out=[[ws[0]]]
    for w in ws[1:]:
        if w['x0']-out[-1][-1]['x1']>gap:out.append([w])
        else:out[-1].append(w)
    return out
def font(ws):
    c=collections.Counter()
    for w in ws:c[(re.sub(r'^[A-Z]{6}\+','',w['fontname']),round(w['size'],1))]+=len(w['text'])
    return c.most_common(1)[0][0]
if __name__=='__main__':
    pdf=pdfplumber.open(sys.argv[1])
    pages=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else range(len(pdf.pages))
    for pi in pages:
        p=pdf.pages[pi];print('=== page',pi+1,round(p.width),round(p.height))
        for r in page_lines(p):
            for s in segs(r):
                f=font(s)
                print('%5.0f %5.0f %5.0f  %-28s %4.1f | %s'%(r['bottom'],s[0]['x0'],s[-1]['x1'],f[0][:28],f[1],' '.join(w['text'] for w in s)[:110]))
