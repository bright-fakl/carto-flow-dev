import sys, json, warnings
sys.path.insert(0, '/home/fakl/carto-flow-dev/tile-quality')
import harness as H
from carto_flow.symbol_cartogram import GridBasedLayout, MosaicLayout
warnings.filterwarnings('ignore')
out, S = sys.argv[1], sys.argv[1]
for key, cls, names in (('grid', GridBasedLayout, H.PLAIN + H.COUNTED), ('mosaic', MosaicLayout, H.PLAIN)):
    rows = {}
    for n in names:
        try:
            data = H.load(n)
            got, tr, dt, msgs = H.run(data, cls())
            rows[n] = dict(mode=data['mode'], seconds=dt, **H.measure(data, got, tr))
        except Exception as e:
            rows[n] = dict(mode=data['mode'], error=f'{type(e).__name__}: {e}'[:200])
            print(key, n, rows[n]['error'], flush=True)
        json.dump(rows, open(f'{S}/q_{key}.json', 'w'))
    print('==', key); H.summarize(f'{S}/q_{key}.json')
