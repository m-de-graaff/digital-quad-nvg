#!/usr/bin/env python3
"""Rebuild the model with each uncertain dimension pushed to the ends of its plausible range and rerun every check.
Run:  python3 tolerance.py [0.39] [0.5]   (2 to 3 minutes per case; resumes; writes tolerance_<display>in.json)"""
import json, os, subprocess, sys, tempfile

CASES = {
    "nominal": {},
    "driver board 28 x 28": dict(drv_w=28.0, drv_l=28.0),
    "driver board 33 x 36": dict(drv_w=33.0, drv_l=36.0),
    "driver parts 6 mm tall": dict(drv_comp=6.0),
    "camera board 24 x 25, holes 21 x 12.5": dict(cam_pcb_w=24.0, cam_pcb_h=25.0, cam_hole_x=21.0, cam_hole_z=12.5),
    "camera lens 34 mm long, 24 mm wide": dict(lens_len=34.0, lens_dia=24.0),
    "eyepiece gap 6.5 mm": dict(ep_bfl=6.5),
    "eyepiece gap 2.5 mm": dict(ep_bfl=2.5),
    "display 3 mm thick": dict(oled_t=3.0),
}
HERE = os.path.dirname(os.path.abspath(__file__))
DISPLAYS = sys.argv[1:] or ["0.39", "0.5"]
for disp in DISPLAYS:
    path = os.path.join(HERE, f"tolerance_{disp}in.json")
    out = json.load(open(path)) if os.path.exists(path) else {}
    for name, ov in CASES.items():
        if name in out:
            continue
        d = tempfile.mkdtemp()
        env = dict(os.environ, NVG_DISPLAY=disp, NVG_OVERRIDE=json.dumps(ov))
        r = subprocess.run([sys.executable, os.path.join(HERE, "quad_nvg.py"), d], env=env, capture_output=True, text=True)
        try:
            rep = json.load(open(os.path.join(d, "report.json")))
            res = dict(all_parts_valid=all(rep["valid"].values()), worst_overlap_mm3=rep["clash_mm3"]["worst"], overlaps=rep["clash_mm3"]["nonzero"],
                       cores_slide_in=all(v == "ok" for v in rep["insertion"].values()), sealed=rep["leak_test"]["all seals fitted"] == "sealed",
                       smallest_clearance_mm=min(v for v in rep["clearance_mm"].values() if v is not None), pod_length_mm=rep["overall_mm"]["pod_length"])
            res["pass"] = res["all_parts_valid"] and res["worst_overlap_mm3"] == 0 and res["cores_slide_in"] and res["sealed"]
        except Exception as e:
            res = dict(error=(r.stderr or str(e))[-400:], **{"pass": False})
        out[name] = res
        print(f'{disp}" | {name}:', "PASS" if res["pass"] else "FAIL", {k: v for k, v in res.items() if k not in ("pass",)}, flush=True)
        json.dump(out, open(path, "w"), indent=1)
