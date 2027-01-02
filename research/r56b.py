src=open('r56.py').read().split("for q in 'AC':")[0]; exec(src)
for nm,ps in (('3 pairs',['GBPJPY','EURJPY','AUDJPY']),('GBPJPY only',['GBPJPY'])):
  D0=D; D=D0[D0.p.isin(ps)]
  for risk in (.002,.003,.005,.01):
    a=sim('C',risk,True,2012,2500);b=sim('C',risk,True,2019,2500);c=sim('C',risk,False,2012,2500)
    print(f'{nm} {risk:.2%}: 2012-26 {a[0]:.0%} ({a[1]:.0f} mo) | 2019-26 {b[0]:.0%} ({b[1]:.0f} mo) | no edge {c[0]:.0%}',flush=True)
  D=D0
