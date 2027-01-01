import sys,json,re,os
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import complete
J=json.load(open('/tmp/work/jobs.json'))
for key,f in J.items():
    if len(sys.argv)>1 and not re.search(sys.argv[1],key):continue
    src={'file':f}
    try:
        o=json.load(open('/tmp/work/out/%s.json'%key));m,x,n=complete.check(src['file'],o)
        m=[y for y in m if 'författningssamling' not in y and 'elanderssverige' not in y]
        print('%-14s src%-6d saknas%-3d extra%-3d'%(key,n,len(m),len(x)))
        for y in m[:int(os.environ.get('N','3'))]:print('     -',y[:230])
        for y in x[:int(os.environ.get('N','3'))]:print('     +',y[:160])
    except Exception as ex:print(key,'ERR',ex)
