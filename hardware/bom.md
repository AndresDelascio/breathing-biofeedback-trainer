# Bill of materials (parts chosen)

These are the parts chosen for stages 1–3, all from Amazon.ca. Prices are the cart prices in **CAD on November 29, 2026**, before tax, each with free one-day delivery. They are listed prices, not the amounts paid. The parts have since been ordered, and the prototype was built with them in December 2026. For the planning ranges these parts replace, see [`docs/budget.md`](../docs/budget.md). For wiring, see [`wiring.md`](wiring.md).

| # | Part (Amazon.ca listing) | Qty | CAD | Purpose |
| ---: | --- | ---: | ---: | --- |
| 1 | [ELEGOO ESP-32 development board, USB-C, CP2102](https://www.amazon.ca/dp/B0D8T7Z1P5) | 2-pack | 22.99 | One board is the trainer: reads both sensors on I²C (GPIO21/22) and streams JSON to the laptop over USB. The second is a spare. Classic ESP32-WROOM-32, 30 pins, so the firmware runs unchanged. |
| 2 | [MAX30102 sensor board (MH-ET LIVE)](https://www.amazon.ca/dp/B0DZP6X86Y) | 5-pack | 25.00 | Fingertip pulse sensor, I²C 0x57. Gives every beat interval for the heart-rate swing per breath. One is used; the rest are spares for bad solder joints. |
| 3 | [Robojax GY-6500 (MPU-6500)](https://www.amazon.ca/dp/B0GX7VWZ34) | 1 | 14.20 | Breathing sensor, I²C 0x68. Strapped flat on the belly; the firmware turns its tilt into breathing rate. Onboard regulator, 3–5 V supply. |
| 4 | [MMOBIEL 830-point breadboards](https://www.amazon.ca/dp/B09CH1DN7V) | 3-pack | 13.59 | Wiring base. The build uses one, holding the ESP32, the MAX30102 and the shared I²C bus; two spare. |
| 5 | [RGBZONE 120 dupont jumpers, 20 cm (M-M, M-F, F-F)](https://www.amazon.ca/dp/B08TWSV2DY) | 1 kit | 8.75 | F-F connects the sensors straight to the ESP32 in stage 1. M-M and M-F connect the breadboard in stage 3. One M-F jumper makes each belt-lead wire (20 cm). Chained 60 cm leads dropped out in testing; see below. |
| 6 | [Trilancer elastic hook-and-loop straps, 61 × 5 cm](https://www.amazon.ca/dp/B099RNRT7Z) | 4-pack | 12.31 | Two overlapped make the belly belt holding the GY-6500 (one 61 cm strap is too short for most waists). One holds the fingertip lightly on the MAX30102 (too tight blocks the pulse). Two spares. |
| 7 | [MG Chemicals 63/37 rosin-core solder, 0.8 mm, 18 g](https://www.amazon.ca/dp/B00425DZGK) | 1 | 7.61 | Solder the loose header pins on the MAX30102 and GY-6500, and move the MAX30102 pull-up jumper if needed. |
| | **Subtotal** | | **104.45** | Before tax. |

## Already owned or still needed

| Item | Status | Purpose |
| --- | --- | --- |
| Soldering iron (Weller WLIRK3012A, 30 W fixed temperature) | Owned | Header pins: 4 mm chisel tip, 2–3 s per joint. |
| Analog multimeter (Sperry SP-5A) | Owned | Check for no short between 3V3 and GND before power-on, and confirm 3.3 V. Continuity on the ohms range (no beep). |
| USB-C **data** cable | In use, not part of this order | Board to laptop. A charge-only cable shows no COM port. |
| 3D-printed finger cradle and belt clip | Later (stages 2–3) | Optional. The straps work without them. |
| Chest-strap reference (Polar H10 or similar) | Stage 4, borrow | Beat-to-beat reference for validation. |

The same order also held two 8×8 WS2812B LED panels for a separate project ([Reaction Pods](https://github.com/AndresDelascio/reaction-pods)). They are not part of this build and not in the subtotal.

## Check these parts before building

1. **MAX30102 pull-up jumper.** The MH-ET LIVE board has a 3-pad jumper labelled `1V8` / `3V3` that sets the SDA/SCL pull-up voltage. It must be on `3V3`. On `1V8` the ESP32 may not read a reliable logic high, and the board would fight the GY-6500's 3.3 V pull-ups on the shared bus. ASSUMPTION: the factory setting is not stated in the listing; check it with a magnifier before power-on.
2. **Board width.** ELEGOO recommends two breadboards side by side for this board, so both pin rows have free holes. The build fits on one. Stage 1 needs no breadboard.
3. **Loose headers.** The MAX30102 header ships unsoldered. Both sensor headers were soldered for this build.
4. **GY-6500 identity.** The firmware only accepts `WHO_AM_I = 0x70` (MPU-6500). If the Serial Monitor shows `GY-6500 not found` with good wiring, a clone chip with a different ID is the likely cause.
5. **Belt lead length.** One 20 cm M-F jumper per wire. Measured 2026-12-04: 60 cm leads (three chained jumpers) gave 37 I²C timeouts in 150 s; 20 cm leads gave none in a 5 min session. Keep the ESP32 close to your belly and tape the wires for strain relief.
