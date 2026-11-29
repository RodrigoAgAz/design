# Build simplified SVG paths from the official province geojson (data only).
import json, math, sys
src, scopes, out = sys.argv[1], sys.argv[2], sys.argv[3]
g = json.load(open(src))
nat = json.load(open(scopes))
sid2code = {m['id']['scopeId']: m['codigo'] for m in nat['mapa']}
def merc(lon, lat): return (lon, -math.degrees(math.log(math.tan(math.pi/4 + math.radians(lat)/2))))
def rings(geom):
    if geom['type'] == 'Polygon': return geom['coordinates']
    return [r for p in geom['coordinates'] for r in p]
feats = {}
for f in g['features']:
    c = sid2code.get(f['properties']['name'])
    if c: feats[c] = [[merc(*pt) for pt in r] for r in rings(f['geometry'])]
def bbox(codes):
    xs=[p[0] for c in codes for r in feats[c] for p in r]; ys=[p[1] for c in codes for r in feats[c] for p in r]
    return min(xs),min(ys),max(xs),max(ys)
def dp(pts, tol):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; dmax, idx = 0, 0
    for i in range(1, len(pts)-1):
        p = pts[i]; dx, dy = b[0]-a[0], b[1]-a[1]
        L = math.hypot(dx, dy) or 1e-9
        d = abs(dy*p[0]-dx*p[1]+b[0]*a[1]-b[1]*a[0]) / L
        if d > dmax: dmax, idx = d, i
    if dmax > tol: return dp(pts[:idx+1], tol)[:-1] + dp(pts[idx:], tol)
    return [a, b]
W = 1000
insets = {'35':'can','38':'can','51':'ceu','52':'mel'}
main = [c for c in feats if c not in insets]
x0,y0,x1,y1 = bbox(main); s = (W-20)/(x1-x0); H_main = (y1-y0)*s + 20
boxes = {'can': (10, H_main+10, 560, 170), 'ceu': (590, H_main+10, 190, 170), 'mel': (800, H_main+10, 190, 170)}
H = H_main + 190
out_f = {}
def emit(code, tf, tol):
    parts=[]
    for r in feats[code]:
        pts=[tf(p) for p in r]
        if len(pts)>3:
            far=max(range(len(pts)), key=lambda i:(pts[i][0]-pts[0][0])**2+(pts[i][1]-pts[0][1])**2)
            pts=dp(pts[:far+1], tol)[:-1]+dp(pts[far:], tol)
        if len(pts) < 3: continue
        area = sum(pts[i][0]*pts[i-1][1]-pts[i-1][0]*pts[i][1] for i in range(len(pts)))/2
        if abs(area) < 0.8 and len(feats[code])>1: continue
        parts.append('M'+'L'.join(f'{x:.1f},{y:.1f}' for x,y in pts)+'Z')
    return ''.join(parts)
for c in main: out_f[c] = emit(c, lambda p:(10+(p[0]-x0)*s, 10+(p[1]-y0)*s), 0.6)
for key, codes in (('can',['35','38']),('ceu',['51']),('mel',['52'])):
    bx,by,bw,bh = boxes[key]; a0,b0,a1,b1 = bbox(codes); pad=22
    k = min((bw-2*pad)/(a1-a0), (bh-2*pad-18)/(b1-b0))
    ox = bx + (bw-(a1-a0)*k)/2; oy = by + 18 + (bh-18-(b1-b0)*k)/2
    for c in codes: out_f[c] = emit(c, lambda p:(ox+(p[0]-a0)*k, oy+(p[1]-b0)*k), 0.5)
json.dump({'w': W, 'h': round(H), 'boxes': boxes, 'paths': out_f}, open(out,'w'), separators=(',',':'))
print('ok', len(out_f), round(H), sum(len(v) for v in out_f.values()))
