![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# 16-PPM Transmitter for IR-UWB Systems with Configurable SLS-Free and SLF-Free Convolutional Encoders

Project for the **IEEE Open Silicon** call (Tiny Tapeout, GlobalFoundries GF180 shuttle, TTGF26c).

Authors: Adan Cruz Peña, Aldo Eleazar Pérez Ramos and Salvador Villarreal Reyes, who shared the original code.
References -> [1] https://doi.org/10.3390/electronics11213496 [2] https://doi.org/10.1002/tee.22178

- Project datasheet: [docs/info.md](docs/info.md)
- Tile top module: `tt_um_ppm16` (`src/project.v`), 1x1, 10 MHz clock.
- Every module name starts with `tt_um_ppm16` (for example `tt_um_ppm16_cc_Module_2`).

## Files

| File | Contents |
|---|---|
| `src/project.v` | Tiny Tapeout wrapper: `ui/uo/uio` pins, `rst_n` (active low) → `RST` |
| `src/PPM_16.v` | `tt_um_ppm16_PPM_16`, core top: PN + PSModule + encoder + decoder + P2S |
| `src/PN_Module.v`, `ShiftRegister.v`, `aZero.v` | 24-bit LFSR |
| `src/PSModule.v`, `EventCounter4.v`, `registro.v`, `ProbaSelec.v` | Source with selectable probability and `Y4CLK` |
| `src/cc_Module_2.v`, `Register3Bits.v` | Convolutional encoder (circuits 1 to 4) |
| `src/decoder4_16.v`, `P2SRegister.v` | 16-slot symbol and serial output |
| `test/test.py` | cocotb testbench with a cycle-accurate reference model (RTL and GL) |

## Pinout

| Pin | Signal | | Pin | Signal |
|---|---|---|---|---|
| ui[1:0] | SelP[1:0] | | uo[3:0] | oArrBits[3:0] |
| ui[2] | S | | uo[4] | oSLF[0] (z2) |
| ui[4:3] | OPselector[1:0] | | uo[5] | oSLF[1] (z1) |
| ui[7:5] | unused | | uo[6] | tx |
| | | | uo[7] | tx_done |
| | | | uio[0] | Bitpro (output) |
| | | | uio[1] | Y4CLK (output) |

## Local simulation

```sh
cd test
make -B            # RTL
```

It should end with `TESTS=4 PASS=4 FAIL=0`.
