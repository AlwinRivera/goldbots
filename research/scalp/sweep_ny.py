exec(open('sweep.py').read().split("rows=[]")[0].replace("E={k:entries(k) for k in ['ny','london','daily']}","E={'ny':entries('ny')}"))
ents=E['ny']; yr=np.array([Dy[k]<20250101 for k,_,_ in ents])
rows=[]
for step,trail,addf,hold in itertools.product([0.5,1,1.5],[1.5,2,2.5,3],[1.0,0.5],[1,2,5]):
    r=np.array([sim(k,d,D,step,trail,addf,hold,6.58) for k,d,D in ents],dtype=float)
    ok=~np.isnan(r); a=r[ok&yr]; b=r[ok&~yr]
    rows.append((np.mean(r[ok]>=100),np.mean(r[ok]>=1000),np.mean(a>=100),np.mean(b>=100),np.mean(r[ok]<0.5),r[ok].max(),r[ok].mean(),step,trail,addf,hold))
rows.sort(reverse=True)
print('P>=100  P>=1000  23-24  25-26  bust   best    avg  step trail addf hold')
for x in rows[:10]: print(f'{x[0]:.2%} {x[1]:.2%}  {x[2]:.2%} {x[3]:.2%} {x[4]:.0%} ${x[5]:7,.0f} ${x[6]:5.2f}  {x[7]:3} {x[8]:4} {x[9]:3} {x[10]}')
cur=[x for x in rows if x[7]==1 and x[8]==1.5 and x[9]==1.0 and x[10]==1][0]
print('CURRENT (step1 trail1.5 full hold1):',f'{cur[0]:.2%} {cur[1]:.2%} 23-24 {cur[2]:.2%} 25-26 {cur[3]:.2%} bust {cur[4]:.0%} best ${cur[5]:,.0f} avg ${cur[6]:.2f}')
