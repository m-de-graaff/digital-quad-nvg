# v0.5 direction: binocular first, bought eyepieces

Decided 28 November 2026. Nothing has been built; nothing below has been measured on a real part.

## Constraints agreed

- About $1,500 delivered to an EU country, VAT and shipping included.
- Four tubes and the GPNVG look stay. Parts print on a home FDM printer.
- Build two working channels first, expand to four later.
- Sealing level and the video chain were left open.

## What changed and why

| | v0.4.1 | v0.5 | Reason |
|---|---|---|---|
| Camera | RunCam Night Eagle 3 | Caddx Ratel 2 | Night Eagle 3 is discontinued; Ratel 2 has the same 19 x 19 mm body, a larger sensor and costs about a third |
| Display | 0.5" 1024 x 768 | 0.39" 1024 x 768 with AV board | With the 18x eyepiece it gives the same view as before, for about EUR 80 less per channel |
| Eyepiece | three 20 x 50 mm achromats in printed seats | GY-NP18 18x ocular, bought assembled | No affordable 20 x 50 mm achromat exists; the ocular is made for this display, sealed, and has its own dioptre adjustment |
| First build | four channels | two inner channels | Budget, and it retires every risk before the second pair is bought |
| Sealing | immersion-proof, seven seals | rain- and splash-proof | FDM prints are porous; the ocular is already sealed |

## Parts, as found on 28 November 2026

Prices include VAT where the shop shows it. Customs duty was not checked.

| Part | Source | Price each |
|---|---|---|
| 0.39" 1024 x 768 OLED with AV board (variant "with AV 3Color") | AliExpress item 1005008087046449 (500+ sold, 4.8 stars) | EUR 105.69 |
| GY-NP18 18x ocular | AliExpress item 1005005714925438 (44 sold) | EUR 49.99, shipping EUR 8.79 |
| Caddx Ratel 2 | drone-fpv-racer.com, radiomasterrc.eu | EUR 30.75 to 32.68 |

GY-NP18 data from the listing: for 0.37" to 0.4" OLED, 18x, 5 mm pupil, exit pupil distance
28.1 / 38.2 mm, distortion under 1 %, dioptre -8 to +3, first lens 24 mm, flange back focus 6.8 mm,
thread M33 x 0.75, 56 g, 38 mm diameter x 25 mm long, IP67.

Rejected on price or fit:

- 0.5" Sony panel with AV board: EUR 172 to 194. The EUR 67 and EUR 78 headline prices on
  AliExpress are for the driver board alone.
- 0.6" 800 x 600 panel: $300 and up.
- Edmund 20 x 50 mm achromat $107 to $123, OptoSigma low-cost $61. Twelve were needed.
- AliExpress achromats: only 12.7 mm diameter, too small for the old eyepiece (about 16.5 mm clear needed).

## Expected view

- 18x means a focal length of 250 / 18 = 13.9 mm. The 0.39" panel is 7.9 x 5.9 mm, so the view is
  about 31.7 x 24 degrees per tube: the same as v0.4.1.
- Sharpness is still set by composite video, about 20/70.

## Cost of the first build (two channels)

| | EUR |
|---|---|
| 2 displays with AV board | 211 |
| 2 oculars | 100 |
| 2 cameras | 65 |
| Camera lenses, windows, power, print material, screws, mount (estimate from the v0.4.1 list) | 200 |
| **Total** | **about 580** |

The second pair of channels would add about EUR 380 in electronics, plus eyepieces (see below).

## The four-tube problem

Two eyepieces 24 degrees apart sit about 12 mm apart at the eye. Any eyepiece wide enough to
show a 32 degree picture is wider than that, so neighbouring lenses must be cut where they meet.
The real goggle does the same. A 38 mm ocular cannot sit next to another one.

So the first build uses the bought oculars on the two inner tubes. The outer tubes are printed
and fitted from the start for the look, and can carry the infrared lights. Making the outer tubes
show a picture needs a purpose-built eyepiece pair with cut lenses for each eye. That is a
separate design, to be done after the binocular works. Cameras, displays and wiring carry over.

## Not yet verified

- Ratel 2: lens thread, sensitivity at 850 nm, and image width in 4:3. If the image is 7.2 mm
  wide, a 12 mm lens gives life-size magnification; the 8 mm lens of v0.4.1 would not.
- GY-NP18: which of the two exit pupil distances is the eye relief, and whether the picture is
  sharp to the corners of the panel.
- Display: outline, thickness and flex position of this seller's module; AV board size.
- All prices at checkout, including duty.

## Order of work

1. Confirm the three unverified part details from seller drawings or by buying one of each.
2. Housing v0.5 in CAD: binocular core around the ocular's M33 thread and 6.8 mm back focus,
   camera aiming mount kept from v0.4.1, outer shells, splash sealing, helmet mount, rear battery pack.
3. Bench rig and acceptance checklist for the first channel.
4. Quad eyepiece design, after the binocular has been looked through.
