# Bench test: one channel before buying four

Buy one of each part (about EUR 330), print nothing but a lens tube, and run these tests in
order. Each one answers a question the computer model cannot. Stop and report at the first failure.

## Buy

1 display with HDMI board, 3 achromats 24 x 41 mm, 1 Raspberry Pi Zero 2 W, 1 Kurokesu 462M-CSI-M12
camera (mono, no filter), 1 M12 lens 8 mm, 1 microSD card, 1 HDMI ribbon (mini to micro), 1 850 nm LED.

## Tests

| # | Question | How | Pass |
|---|---|---|---|
| 0 | Are the eyepiece lenses thin enough? (Do this first: it costs EUR 42 and decides the eyepiece.) | Measure the centre thickness of one lens with callipers | 10 mm or less. Thicker lenses cannot focus on the display as a stack of three (`analysis/eyepiece_v06_tolerance.py`) |
| 1 | Do the parts match the model? | Measure every row of the "Assumed" table in `BUILD_NOTES.md` | Each within 0.5 mm, or the parameter is changed and the checks rerun |
| 2 | Does the display run from the Pi? | HDMI ribbon plus 5 V to the driver board's own power pins (the design always wires this) | Steady picture for 10 minutes |
| 3 | What is the eyepiece focal length? | Stack the three lenses in a printed tube, focus a distant light onto paper, measure lens-to-paper | Gap of 2.5 to 8 mm (the range the core's travel covers); note the value |
| 4 | How wide and sharp is the picture? | Show a test grid on the display, look through the stack at 22 mm | Whole panel visible; single pixels visible in the centre; text readable in the corners |
| 5 | How long is the delay? | Film a running stopwatch and the display together with a phone at 240 pictures per second | 80 ms or less |
| 6 | Is the view life-size? | One eye through the channel, one eye bare, look at a door frame | Both pictures the same size after setting the crop |
| 7 | What does it see in the dark? | Outdoors, no moon if possible, LED off and on | Person visible at 20 m with the LED at 1 W; note the moonlight result |
| 8 | Does it overheat? | all four Pi boards running in the closed printed bridge bar for 30 minutes at room temperature, `vcgencmd measure_temp` | Below 75 deg C |
| 9 | Can the lenses be cut? | Grind the flat on one lens with a diamond plate and water | No chips reaching the clear area |

## If a test fails

| Test | Fallback |
|---|---|
| 0 | Try another seller's 24 mm lenses, or build with two lenses per eyepiece: that works with any lens shape but shows only about 20 deg per tube (26 deg with 0.5" displays), and the housing is not modelled for it |
| 2 | Check the board's power pin-out with the seller |
| 3, 4 | Change `ep_efl` / `ep_bfl`, or try other lenses; the lens seats are parametric |
| 5 | Try 720p at 60 pictures per second, then a Pi 5; if still too slow, go back to composite video for speed |
| 8 | Enlarge the vents, or fit an aluminium lid |
| 9 | Use the 0.5" version, where only eight lenses need cutting |
