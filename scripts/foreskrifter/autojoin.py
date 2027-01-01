import re,sys,glob,os
D='/home/user/Lagbok/scripts/foreskrifter/texter/'
rx=next((a for a in sys.argv[1:] if not a.startswith('-')),'')
for f in sorted(glob.glob(D+'*.txt')):
    if rx and not re.search(rx,f):continue
    L=open(f,encoding='utf-8').read().split('\n');out=[];i=0;n=0
    while i<len(L):
        a=L[i]
        if (i+2<len(L) and L[i+1]=='' and a and not a.startswith(('@','#','=','§')) and L[i+2] and re.match(r'[a-zåäö]',L[i+2]) and not re.match(r'[a-zåäö]\) |[ivx]+\) ',L[i+2]) and ' ¦ ' not in a and ' ¦ ' not in L[i+2] and '|' not in a and '|' not in L[i+2] and not L[i+2].startswith('ska ärendet') and 'PMFS-2026-23' not in f
            and (re.search(r'\w-$',a) or (re.match(r'(\d+\.|[a-z]\)|–|-) ',a) and not re.search(r'[.,;:!?)]$|\b(och|eller|samt)$',a)))):
            b=L[i+2]
            if a.endswith('-') and not re.match(r'(och|eller|samt|respektive)\b',b):j=a[:-1]+b
            else:j=a+' '+b
            print('%s: …%s ¶ %s'%(os.path.basename(f)[:-4],a[-40:],b[:40]))
            L[i:i+3]=[j];n+=1;continue
        out.append(a);i+=1
    if n and '-n' not in sys.argv:open(f,'w',encoding='utf-8').write('\n'.join(L))
