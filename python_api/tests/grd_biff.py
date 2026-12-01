"""Read numeric cached BIFF8 cells of the original GRD workbook. Not a general XLS engine."""
import struct as s

def read_grd(path):
    b=path.read_bytes();u=lambda o:s.unpack_from('<I',b,o)[0];size=1<<s.unpack_from('<H',b,30)[0];sec=lambda i:b[(i+1)*size:(i+2)*size];fat=[]
    for i in range(109):
        k=u(76+4*i)
        if k<0xfffffffa:fat+=list(s.unpack('<'+'I'*(size//4),sec(k)))
    def chain(i):
        out=b'';seen=set()
        while i<0xfffffffa and i not in seen:seen.add(i);out+=sec(i);i=fat[i]
        return out
    d=chain(u(48));book=None
    for i in range(0,len(d),128):
        x=d[i:i+128];n=s.unpack_from('<H',x,64)[0];name=x[:max(n-2,0)].decode('utf-16le')
        if name in ('Workbook','Book'):book=chain(s.unpack_from('<I',x,116)[0])[:s.unpack_from('<I',x,120)[0]]
    if book is None:raise ValueError('Missing Workbook stream')
    def records(i=0):
        while i+4<=len(book):
            t,n=s.unpack_from('<HH',book,i);yield t,book[i+4:i+4+n];i+=4+n
            if t==10:break
    pos=next(s.unpack_from('<I',d)[0] for t,d in records() if t==0x85)
    def rk(x):
        v=(s.unpack('<i',s.pack('<I',x))[0]>>2) if x&2 else s.unpack('<d',s.pack('<II',0,x&0xfffffffc))[0];return v/100 if x&1 else v
    cells={};addr=lambda r,c:f'{chr(65+c)}{r+1}'
    for t,d in records(pos):
        if t not in (0x203,0x27e,6,0xbd):continue
        r,c,xf=s.unpack_from('<HHH',d)
        if t==0xbd:
            for j in range((len(d)-6)//6):cells[addr(r,c+j)]=rk(s.unpack_from('<I',d,6+6*j)[0])
        elif t==0x203:cells[addr(r,c)]=s.unpack_from('<d',d,6)[0]
        elif t==0x27e:cells[addr(r,c)]=rk(s.unpack_from('<I',d,6)[0])
        elif d[12:14]!=b'\xff\xff':cells[addr(r,c)]=s.unpack_from('<d',d,6)[0]
    return cells
