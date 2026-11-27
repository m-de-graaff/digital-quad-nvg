# The real goggle: L3Harris GPNVG-18

Reference figures the DIY design is measured against. Sources are listed at the end.

## Published specifications

| | Value | Source |
|---|---|---|
| Field of view | 97 deg (+/-2) horizontal x 40 deg (+/-2) vertical | L3Harris spec sheet |
| Image tubes | four 18 mm MX-10160 style image intensifiers | L3Harris spec sheet |
| Size (maker) | 23.11 x 11.68 x 10.41 cm (9.1 x 4.6 x 4.1 in) | L3Harris spec sheet |
| Size (retailers) | 5.625 in long x 8.5 in wide x 3.75 in high (143 x 216 x 95 mm) | TNVC, Arms Unlimited |
| Weight | under 800 g without accessories; retailers list 27 oz (765 g) | spec sheet; retailers |
| Magnification | 1x | retailers |
| Eye relief | 25 mm | Steele Industries |
| Objective lens | 27 mm, f/1.2, focus 18 in to infinity | Steele Industries |
| Dioptre | -0.5 standard, snap-on windows +0.5 to -2.5 | spec sheet; retailers |
| Power | four CR123A in a remote battery pack, about 30 hours | retailers |
| Sealing | immersion 1 m for 120 minutes | L3Harris spec sheet |
| Price | around US$49,000 (one retailer listing) | Army Surplus World |

The two size rows disagree because makers and retailers measure different things (with and
without mount parts). The DIY model was compared against 231 mm width and 104 mm height.

## Optical layout
- A standard binocular goggle shows 40 deg. The quad adds two outer tubes pointing outwards.
- Patent family for the four-tube goggle (Insight Technology, US 6,462,867 and 6,462,894): the
  inner channels are coaxial with the eye and each shows about 40 deg; the outer channels are
  angled outwards by "about 27-30 deg, preferably about 28.5 deg".
- 28.5 deg + 40 deg per tube gives 11.5 deg of overlap between an inner and an outer tube and
  2 x (28.5 + 20) = 97 deg in total.

![Field of view of the real goggle and of this design](../04_images/research_fov_comparison.png)

*What each goggle shows, both eyes together. Made by `05_analysis_code/research_figures.py`.*

## What that means for a digital copy
- The real goggle gets 40 deg per tube from an 18 mm image tube and a purpose-made eyepiece.
- A 0.5" micro-OLED behind an eyepiece of stock lenses gives 31.7 x 23.5 deg per tube (this
  design). With the same 28.5 deg splay only 3 deg of overlap would be left and the seam shows.
  The design therefore uses 24 deg and ends at about 80 deg in total.
- A digital goggle needs infrared light or a very sensitive sensor; an image tube amplifies
  starlight directly. Expect the DIY unit to depend on an 850 nm illuminator.

![Four views of the v0.4.1 model with dimensions](../04_images/preview_views.png)

*The DIY model next to the real goggle's width and height. Made by `03_design/current_v0.4.1/render.py`.*

## Sources
- L3Harris GPNVG spec sheet: https://l3harris.com/sites/default/files/2025-01/cs-ivs-white-phosphor-ground-panoramic-night-vision-gpnvg-spec-sheet.pdf
- L3Harris product page: https://www.l3harris.com/all-capabilities/ground-panoramic-night-vision-goggle-gpnvg
- TNVC listing: https://tnvc.com/shop/l3harris-gpnvg-ruggedized-bridge/
- Arms Unlimited listing: https://armsunlimited.com/l3-harris-gpnvg-18-ground-panoramic-night-vision-goggle/
- Steele Industries listing: https://steeleindustries.com/?p=157546
- Rooftop Defense listing: https://www.rooftopdefense.com/?p=18616
- Army Surplus World listing: https://www.armysurplusworld.com/l3-harris-gpnvg-18-ground-panoramic-night-vision-goggle
- US 6,462,867: https://patents.google.com/patent/US6462867
- US 6,462,894: https://patents.google.com/patent/US6462894
