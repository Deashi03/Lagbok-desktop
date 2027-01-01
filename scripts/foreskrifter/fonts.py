import pdfplumber,sys,collections,re,glob,os
for f in sorted(glob.glob(sys.argv[1])):
    try:
        pdf=pdfplumber.open(f);c=collections.Counter()
        for p in pdf.pages[:6]:
            for ch in p.chars:c[(re.sub(r'^[A-Z]{6}\+','',ch['fontname'])[:22],round(ch['size'],1))]+=1
        p=pdf.pages[0]
        print(os.path.basename(f)[:26].ljust(26),len(pdf.pages),'%dx%d'%(p.width,p.height),'img%d'%sum(len(p.images) for p in pdf.pages),' '.join('%s/%s:%d'%(k[0],k[1],v) for k,v in c.most_common(4)))
    except Exception as e:print(f,'ERR',e)
