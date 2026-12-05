import ftmo_k0 as F
for label, k in (("half edge", 0.5), ("measured edge", 1.0), ("no edge", 0.0)):
    X = F.dist(k); print(label)
    for ro, rn in ((0.015,0.03),(0.02,0.04),(0.03,0.03),(0.03,0.05)):
        f,a,ev,md = F.run(X, ro, rn, N=3000)
        print(f"  {ro:.1%}/{rn:.0%}: funded {f:5.1%} median days {md}  EV {ev:+.0f}")
