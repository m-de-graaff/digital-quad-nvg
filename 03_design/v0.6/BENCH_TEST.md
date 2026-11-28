# Bench test: one channel before buying four

Buy one of each part (about EUR 260), print nothing but a lens tube, and run these tests in
order. Each one answers a question the computer model cannot. Stop and report at the first failure.

## Buy

1 display with HDMI board, 3 achromats 24 x 41 mm, 1 Raspberry Pi Zero 2 W, 1 IMX462 camera with
M12 mount, 1 M12 lens 8 mm, 1 microSD card, 1 HDMI ribbon (mini to micro), 1 850 nm LED.

## Tests

| # | Question | How | Pass |
|---|---|---|---|
| 1 | Do the parts match the model? | Measure every row of the "Assumed" table in `BUILD_NOTES.md` | Each within 0.5 mm, or the parameter is changed and the checks rerun |
| 2 | Does the display light up from the Pi alone? | HDMI ribbon only, no extra power wire | Steady picture for 10 minutes |
| 3 | What is the eyepiece focal length? | Stack the three lenses in a printed tube, focus a distant light onto paper, measure lens-to-paper | Gap of 2 to 6 mm; note the value |
| 4 | How wide and sharp is the picture? | Show a test grid on the display, look through the stack at 22 mm | Whole panel visible; single pixels visible in the centre; text readable in the corners |
| 5 | How long is the delay? | Film a running stopwatch and the display together with a phone at 240 pictures per second | 80 ms or less |
| 6 | Is the view life-size? | One eye through the channel, one eye bare, look at a door frame | Both pictures the same size after setting the crop |
| 7 | What does it see in the dark? | Outdoors, no moon if possible, LED off and on | Person visible at 20 m with the LED at 1 W; note the moonlight result |
| 8 | Does it overheat? | Pi in a closed printed box for 30 minutes at room temperature, `vcgencmd measure_temp` | Below 75 deg C |
| 9 | Can the lenses be cut? | Grind the flat on one lens with a diamond plate and water | No chips reaching the clear area |

## If a test fails

| Test | Fallback |
|---|---|
| 2 | Feed the driver board 5 V on its own header |
| 3, 4 | Change `ep_efl` / `ep_bfl`, or try other lenses; the lens seats are parametric |
| 5 | Try 720p at 60 pictures per second, then a Pi 5; if still too slow, go back to composite video for speed |
| 8 | Add vents under an overhang, or an aluminium lid |
| 9 | Use the 0.5" version, where only eight lenses need cutting |
