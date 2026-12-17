import scipy.io as sio
for n in [97,98,99,100,105,209,237]:
    m=sio.loadmat(f"data/raw/{n}.mat")
    print(n,{k:v.shape for k,v in m.items() if not k.startswith('__')})
