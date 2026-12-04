import sys,json
for f in sys.argv[1:]:
  for l in open(f):
    if not l.startswith('{'): continue
    d=json.loads(l); print(d['case'],d['variant'],round(d['seconds']) if d['seconds']==d['seconds'] else '-',d.get('rounds'),round(d['ipq_mean'],3),round(d['ipq_min'],3),d['ipq_min_name'],'err',round(d['area_err_max'],4),'ov',d['overlap_frac']>1e-9,'holes',d['holes'],'L',len(d['lost']),'G',len(d['gained']),d['lost'][:14],d['gained'][:10])
