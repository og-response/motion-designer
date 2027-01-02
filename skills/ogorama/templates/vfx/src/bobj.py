"""The solver's own mesh files: count, points, count, normals, count, triangles."""
import gzip, numpy as np
def read(p):
    b=gzip.open(p).read(); n=int(np.frombuffer(b,"<i4",1)[0]); v=np.frombuffer(b,"<f4",3*n,4).reshape(-1,3); o=4+12*n; m=int(np.frombuffer(b,"<i4",1,o)[0]); o+=4+12*m; t=int(np.frombuffer(b,"<i4",1,o)[0]); return v,np.frombuffer(b,"<i4",3*t,o+4).reshape(-1,3)
