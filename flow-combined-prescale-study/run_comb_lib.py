import make_figures as M
import shapely
def shapes(C, geoms):
    out = {}
    for name, regions, part in C["shapes"]:
        a = M.shape_of(C["geoms"], regions, part); x = M.shape_of(geoms, regions, part)
        x = shapely.union_all([p for p in shapely.get_parts(x) if p.geom_type in ("Polygon", "MultiPolygon")])
        out[name[:12]] = round(float(M.iou_similarity(M.normalize(a), M.normalize(x))), 2) if x.area > 0 else 0
    return out

