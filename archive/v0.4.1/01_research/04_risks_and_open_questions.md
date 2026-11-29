# Will it work? Risks and open questions

Short answer: the design is consistent on paper and nothing in it is exotic, but no part of it
has been printed, wired, sealed or looked through. Treat it as a well-checked first draft.

![Render of the v0.4.1 model](../04_images/preview_hero.png)

*The current model. A render, not a photo: nothing has been built.*

## What has been verified, and how

| Claim | Evidence |
|---|---|
| Parts do not collide, over the focus travel and at IPD 56 / 64 / 74 mm | CAD overlap check on every pair, including wires and screws; the check is proven to catch deliberate errors |
| Cores slide in from the front, caps plug in | CAD insertion sweep |
| No open path from outside to inside with all seals fitted | CAD leak-path test; removing any single seal opens a path |
| Printable parts are closed solids | mesh check on every STL |
| Eyepiece sharpness, field of view, focus travel | ray trace with a published lens prescription |
| Real goggle's figures, camera and display data, prices | maker and seller pages (see sources) |

## What has not been verified

| Risk | Why it matters | How to retire it cheaply |
|---|---|---|
| Driver board size, connector positions, flex exit | the core is modelled on a 28 x 28 mm board | get the seller's drawing or buy one display first |
| Camera screw holes and image width in 4:3 | collar fit; magnification and seam match | measure one camera; measure its view with the 8 mm lens |
| Generic achromats differ from the traced prescription | sharpness may be worse | buy 3, build one tube, look through it |
| Grinding flats on cemented doublets | chipping or delamination | practise on one lens; grind wet and slowly |
| FDM prints leak through layer lines | "sealed" on paper only | coat inside with epoxy; dunk-test an empty pod |
| Printed lens seats are not perfectly round or square | decentring blurs the picture | ream the bore; test before bonding |
| Composite chain sharper or softer than the standard figure | sets the real picture quality | compare one channel against a chart |
| Low-light noise and motion blur | may dominate in real darkness | test one camera at night with and without IR |
| Heat and fogging in a sealed pod | about 1.7 W per pod | run a closed pod for an hour; add silica gel |
| Latency | composite chain is expected to be a frame or two | wave a hand in front of one channel |
| Binocular alignment holds over time | pads can creep | re-check after a game; lock the screws |
| Weight on the helmet, about 553 g plus battery | neck strain; counterweight needed | weigh the first pod |
| Mount shoe is a placeholder | must match your helmet mount | measure the mount, change the shoe |
| Local rules on IR devices and look-alike military gear | varies by site and country | ask the site |

## Suggested order of work
1. Buy one camera, one display with driver, one 8 mm lens and three achromats.
2. Print one eyepiece module section and one core. Build one working channel on the bench.
3. Decide on generic or catalogue lenses, analog or digital, and the tube angle from what you see.
4. Only then buy the rest and print the pods.
