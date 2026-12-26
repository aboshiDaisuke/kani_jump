# 32bit float の WAV を読む
import struct
import numpy as np
def load(f):
    b=open(f,'rb').read(); p=12
    while True:
        i=b[p:p+4]; n=struct.unpack('<I',b[p+4:p+8])[0]
        if i==b'fmt ': ch=struct.unpack('<H',b[p+10:p+12])[0]
        if i==b'data': break
        p+=8+n+(n&1)
    n=min(n,len(b)-p-8)//(4*ch); return np.frombuffer(b[p+8:p+8+n*4*ch],'<f4').reshape(-1,ch)
