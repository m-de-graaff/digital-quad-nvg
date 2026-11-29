import itertools, json, numpy as np
import optics as o

def stack(n, fd, dia, pattern, gap):
    """n cemented achromats; pattern: string of 'c' (crown towards the eye) / 'f' (flint towards the eye)"""
    d = o.achromat(fd, dia)
    els = []
    for i, p in enumerate(pattern):
        if i: els.append(("gap", gap))
        els += d if p == "c" else o.flipped(d)
    return els

rows = []
for er in (22.0, 18.0):
    for n in (2, 3):
        for pattern in ("".join(p) for p in itertools.product("cf", repeat=n)):
            for fd in ((26, 30, 34, 38) if n == 2 else (40, 46, 52, 60)):
                for dia in (20, 22):
                    for gap in (0.5, 2.0):
                        try:
                            els = stack(n, fd, dia, pattern, gap)
                            a = o.analyse(els, er=er, half_w=5.07)
                        except Exception as e:
                            continue
                        if a["bfl"] < 4.0 or a["fields"][-1]["light_pct"] < 70: continue
                        rows.append(dict(er=er, n=n, pattern=pattern, fd=fd, dia=dia, gap=gap, efl=a["efl"], bfl=a["bfl"], length=a["length"], hfov=a["hfov"],
                                         centre=a["fields"][0]["blur_arcmin"], mid=a["fields"][1]["blur_arcmin"], zone=a["fields"][2]["blur_arcmin"], edge=a["fields"][3]["blur_arcmin"],
                                         worst=a["worst_blur"], worst_ref=a["worst_blur_refocused"], light=a["fields"][-1]["light_pct"],
                                         dist=a["fields"][-1]["distortion_pct"], fringe=a["fields"][-1]["colour_fringe_arcmin"]))
json.dump(rows, open("search.json", "w"))
print(len(rows), "designs")
for er in (22.0, 18.0):
    for n in (2, 3):
        sel = sorted([r for r in rows if r["er"] == er and r["n"] == n and 13.5 <= r["efl"] <= 18.5], key=lambda r: r["worst_ref"])[:4]
        print(f"\n== eye relief {er}, {n} achromats: best by worst blur (refocused)")
        for r in sel:
            print(f"  {r['pattern']} f{r['fd']} d{r['dia']} gap{r['gap']}: EFL {r['efl']} BFL {r['bfl']} len {r['length']} HFOV {r['hfov']} | blur c/mid/zone/edge {r['centre']}/{r['mid']}/{r['zone']}/{r['edge']}' | refocused worst {r['worst_ref']}' | light {r['light']}% dist {r['dist']}% fringe {r['fringe']}'")
