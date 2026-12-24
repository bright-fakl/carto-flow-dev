import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
f,a=plt.subplots(figsize=(11,6.2)); a.set_xlim(0,110); a.set_ylim(0,62); a.axis("off")
def b(x,y,w,h,t,s,c):
    a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=1.2",fc=c,ec="#445",lw=1)); a.text(x+w/2,y+h-1.8,t,ha="center",va="top",weight="bold",fontsize=10.5); a.text(x+w/2,y+h-5.4,s,ha="center",va="top",fontsize=8.6,linespacing=1.35)
def w(x0,y0,x1,y1,s="-|>"): a.annotate("",(x1,y1),(x0,y0),arrowprops=dict(arrowstyle=s,color="#445",lw=1.5))
G,B,O="#eef0f3","#d9e8f7","#fbeed6"
b(2,38,20,17,"Read","polygons in any\ncoordinate system;\nknows longitude 180,\npoles, file rules",O)
b(33,36,44,21,"The map","points: (x, y) or a place on the globe\nborders: which points, region on each side\none list of borders for all states of a run\n\nplane or sphere: length, area, step, middle of an edge",B)
b(88,38,20,17,"View","polygons for a table,\na plot, a globe, a frame;\nknows longitude 180,\npoles, map edges",O)
w(22,46.5,33,46.5); w(77,46.5,88,46.5)
b(2,8,24,19,"Flow","moves the points\n(same borders)\ngrid filled from borders;\nrepair adds marked\npoints to all states",G)
b(30,8,22,19,"Compaction","moves the points and\nchanges who borders\nwhom: new map",G)
b(56,8,22,19,"Voronoi","makes new cells:\nnew map",G)
b(82,8,26,19,"Symbols, tiles, grids of\nshapes, splits, dots","\ntake a map as input,\nreturn shapes",G)
for x in (14,41,67): w(x+2,27,42+(x-14)*.45,36,"<|-|>")
w(74,36,93,27)
a.text(55,2.5,"A save file holds the list of borders once and the points of each state.",ha="center",fontsize=9.5,style="italic")
f.savefig("end_state.png",dpi=130,bbox_inches="tight")
