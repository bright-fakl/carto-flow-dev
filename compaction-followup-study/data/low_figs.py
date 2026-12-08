import pickle, glob
import draw
D = {}
for f in glob.glob("data/low_*.pkl"):
    D.update(pickle.load(open(f, "rb")))
KS = [1.0, 1.25, 1.5, 1.75]
CF = ["default", "s1c30", "s1c0"]
NAME = {"default": "strength 0.3, cw 30", "s1c30": "strength 1, cw 30", "s1c0": "strength 1, cw 0"}
for case in ["sa", "us", "eu", "af"]:
    P = []
    for c in CF:
        for k in KS:
            m, g = D[(case, c, k)]
            P.append((f"{NAME[c]}\ncost {2-k:.2f}\nB {m['borders']/1e6:.1f}M C {m['coast']/1e6:.1f}M comp {m['comp']:.2f}", g))
    draw.grid(f"figs/low_cost_{case}.png", P, case, ncol=4, w=2.6 if case == "sa" else 3.0)
print("table: change of border length from cost 1 to cost 0.25 / coast / compactness / pairs lost")
for case in ["sa", "us", "eu", "af"]:
    for c in CF:
        a, b = D[(case, c, 1.0)][0], D[(case, c, 1.75)][0]
        print(case, c, f"B {100*(b['borders']/a['borders']-1):+.0f}%  C {100*(b['coast']/a['coast']-1):+.0f}%  comp {a['comp']:.2f}->{b['comp']:.2f}  lost {a['lost']}->{b['lost']}")
