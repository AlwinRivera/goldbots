import numpy as np, itertools
D='/mnt/user-data/uploads/dev/GoldTurboScalper/data/'
def load(f):
    a=np.genfromtxt(D+f,delimiter=',',dtype=None,encoding=None,usecols=(0,1,2,3,4,5))
    day=np.array([int(x.replace('.','')) for x in a['f0']]); hm=np.array([int(x[:2])*60+int(x[3:]) for x in a['f1']])
    return day,hm,a['f2'].astype(float),a['f3'].astype(float),a['f4'].astype(float),a['f5'].astype(float)
parts=[load(f) for f in ['GOLD_M1_2023_2024.csv','GOLD_M1_2025.csv','GOLD_M1.csv']]
day,hm,o,h,l,c=[np.concatenate([p[i] for p in parts]) for i in range(6)]
np.savez('m1.npz',day=day,hm=hm,o=o,h=h,l=l,c=c); print(len(day),day[0],day[-1])
