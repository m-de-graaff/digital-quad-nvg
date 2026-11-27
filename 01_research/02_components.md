# Components: what was chosen and why

One channel = camera lens -> camera -> composite video -> display driver -> micro-OLED -> eyepiece.
Four identical channels, one 5 V feed. Prices are in `02_shopping_list/`.

![One electronics core and the wiring diagram](../04_images/preview_wiring.png)

*One of the four identical channels, and how they are powered. Made by `render.py`.*

## Camera: RunCam Night Eagle 3 (analog)
- 19 x 19 mm body, M12 lens mount, M2 side holes, 5-24 V, 250 mA at 5 V, composite video out
  (PAL/NTSC switchable), black-and-white.
- 1/2.8" 2-megapixel "starlight" sensor, sensitivity listed as 11390 mV/Lux-sec.
- Stock lens view in 4:3: 97 deg diagonal, 75 deg horizontal, 56 deg vertical. The stock lens is
  replaced by an 8 mm lens.
- Why analog: a composite camera plugs straight into a composite display driver, with no
  computer in between, about 0.25 A per camera and almost no delay. That keeps four channels
  cheap and simple. The cost is sharpness (see `03_image_clarity.md`).
- Not verified: exact position and depth of the side screw holes, and the width of the image
  area in 4:3 mode (4.17 mm assumed from a 1/2.8" 16:9 sensor cropped at the sides).

## Display: 0.5" micro-OLED, 1024 x 768, with composite driver board
- Panels of this type are sold with a choice of driver board: AV/CVBS (composite), HDMI or VGA.
  Sellers describe them for night-vision and viewfinder use.
- Active area 10.14 x 7.64 mm, module outline 17.8 x 15.2 mm (seller listings), 61-pin flex.
- The 0.39" panel used up to v0.3 is cheaper, but with a sharp eyepiece its picture is only
  about 25 deg wide, less than the angle between the tubes. See the answer to "bigger or round
  screens" in the design history.
- Round panels of this class are not sold. A round view is made with a round mask.
- Not verified: thickness of the module, where the flex leaves it, size and connector positions
  of the driver board (28 x 28 mm assumed). Get the seller's drawing before ordering four.

## Eyepiece: three cemented achromats per channel
- 20 mm diameter, 50 mm focal length, crown side towards the eye, 0.5 mm apart. Combined focal
  length 18.96 mm, 22 mm eye relief.
- Traced with the published prescription of Edmund Optics #49-945
  (R 36.92 / -25.65 / -77.89 mm, 4.8 + 2.0 mm thick, N-SSK8 / N-SF56).
- Why not one lens: ray tracing shows a single lens, a plastic asphere or two plano-convex
  lenses all blur to tens of arc-minutes a few degrees off-centre.
- Also tried and rejected: a field-flattening lens in front of the display (it swaps edge
  defocus for a blur the eye cannot focus away); stacks using the 40 mm version of the lens
  (wider view, but too little room behind the last lens or worse edges).
- Generic 20 x 50 achromats cost a tenth as much but have unknown prescriptions.

![Section through the eyepiece and the camera aiming mount](../04_images/preview_optics.png)

*The three-lens eyepiece in section, and the camera on its three aiming screws. Made by `render.py`.*

## Camera lens: 8 mm M12
- With the 18.96 mm eyepiece and the assumed 4.17 mm image width, 8 mm gives a 29 deg view shown
  at 1.03x life size. 6 mm would show everything at 0.8x and doubled at the seam.
- No IR-cut filter. Focus at about 5 m and lock.

## Infrared light
- 850 nm, flood beam, on the helmet. Anything from a cheap zoom torch to a purpose-made
  illuminator works; brightness and beam evenness differ.

## Power
- One 5 V feed, about 1.4 A (four cameras about 1.0 A, four displays about 0.4 A).
- Waterproof 2-pin panel socket on the bridge, 470 uF buffer capacitor in the bridge pocket,
  one potted wire pair into each pod, an inline 2-pin connector per channel.
- No battery box is designed. A 10,000 mAh power bank would run it for several hours on paper.

## Housing
- Two one-piece pods, two eyepiece modules, four objective caps, four slide-in electronics
  cores, four camera collars, spacer rings, bridge and cover. Seven seals. See
  `03_design/current_v0.4.1/BUILD_NOTES.md`.

![Pod cut open, and section with the seven seals](../04_images/preview_internals.png)

*Where everything sits inside a pod, and where the water is kept out. Made by `render.py`.*

## Sources
- RunCam Night Eagle 3: https://shop.runcam.com/runcam-night-eagle-3/ , https://www.getfpv.com/runcam-night-eagle-3-night-vision-fpv-camera.html , https://robu.in/?p=1284029
- 0.5" micro-OLED modules and driver options: https://szcontrol.en.alibaba.com/productgrouplist-807119101/Micro_Display.html , https://www.tindie.com/products/hicenda/05-micro-oled-display-1024rgbx768-for-arvr/ , http://szcontrol.com/Index/pdetail/id/146.html
- Module outline 17.8 x 15.2 mm: https://www.walmart.com/ip/Micro-AMOLED-Display-0-5-Micro-DISPLAY-1024-RGB-X768-High-Resolution-500cd-m2-Brightness-60hz-RGB-for-Gun-Sights/18688505410 , https://www.tindie.com/products/oled-modules/micro-video-glasses-oled-display-05-1280x960
- Edmund Optics 20 x 50 mm achromat: https://www.edmundoptics.com/p/20mm-dia-x-50mm-fl-vis-0deg-coated-achromatic-lens/10458/
- Edmund Optics 20 x 40 mm achromat (prescription via 3DOptix): https://www.3doptix.com/catalog/optics/lens/edmund-optics/47-735-INK
- 8 mm M12 lenses: https://www.sparkfun.com/m12-mount-12-mp-8mm-lens.html , https://www.arducam.com/blog/?p=4851
