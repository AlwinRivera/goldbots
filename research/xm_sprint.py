exec(open('xm_bold.py').read().split("print('8 weeks")[0])
exec("def hybrid"+open('xm_bold.py').read().split("def hybrid")[1].split("print('--- hybrid")[0])
for sw in [4,8,12]:
    w=hybrid(switch=sw)
    print(f'bold for {sw:2d} wks: by wk4 {(w<=4).mean():.0%} wk6 {(w<=6).mean():.0%} wk8 {(w<=8).mean():.0%} wk12 {(w<=12).mean():.0%} wk17 {(w<=17).mean():.0%} wk22 {(w<=22).mean():.0%}')
