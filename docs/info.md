## How it works

**16-PPM Modulator for IR-UWB Systems Using a Convolutional Encoder.** It is the same design submitted to the Silicluster v3 call (version 5), wrapped for Tiny Tapeout. The original code was shared by Dr. Aldo Eleazar Pérez Ramos. Everything runs from the single `clk` input (designed and tested at 10 MHz), and `rst_n` is an asynchronous reset, active low.

The signal chain is:

1. **PN source.** A 24-bit LFSR (x^24 + x^23 + x^22 + x^17 + 1, period 2^24 - 1) with a lock-up detector that injects a `1` after reset.
2. **Probability selector (PSModule).** Every 4 clocks (`Y4CLK`), four LFSR bits are registered and used as the index into a constant 16-bit vector. `SelP` picks how many ones the vector has, so the information bit `Bitpro` is `1` with probability 1/16, 1/8, 1/4 or 1/2. The information bit always comes from this internal source.
3. **Convolutional encoder.** It advances on `Y4CLK` and has four circuits, selected with `OPsel` and with feedback enabled by `S`:
   - circuits 1 to 3 produce a 4-bit word (`ArrBits`) that sets the pulse position;
   - circuit 4 is a rate 1/2 recursive encoder (feedforward (27,31) octal, feedback (23) octal), and its output appears only on `SLF_z1` and `SLF_z2`. In this mode `ArrBits = 0000`.
4. **4-to-16 decoder and parallel-to-serial register.** The word becomes a 16-slot symbol, which is sent on `TX` one slot per clock, LSB first. `TX_DONE` is high during the last slot (15), and the next symbol is loaded on that clock edge.

`Y4CLK` is a one-cycle pulse every 4 clocks, and its 4th pulse coincides with `TX_DONE`. The encoder takes 4 bits per 16-slot symbol, and the word of the 4th bit is the one transmitted.

## How to test

1. Set the clock to 10 MHz, or lower, and pulse `rst_n` low.
2. Select the configuration with the `ui` switches:

| Input | Function |
|-------|----------|
| `SelP1 SelP0` | 00 = 1/16, 01 = 1/8, 10 = 1/4, 11 = 1/2 |
| `S` | 1 = encoder feedback on |
| `OPsel1 OPsel0` | 00 = circuit 1, 01 = circuit 2, 10 = circuit 3, 11 = circuit 4 (SLF) |

3. Watch `TX` and `TX_DONE` on an oscilloscope or logic analyser. Exactly one pulse appears in each 16-slot frame, at the slot given by `ArrBits`, except for the first frame after reset, which is empty.
4. The PN sequence restarts at every reset, so the output is repeatable. Example (`SelP = 11`, `S = 1`, circuit 1): after reset, symbols 1 to 8 carry their pulse in slots 8, 11, 8, 4, 1, 4, 9 and 14.
5. To measure the selected probability, count the ones on `Bitpro` at each `Y4CLK` pulse.

The cocotb testbench in `test/` compares every output against a cycle-accurate reference model.

## External hardware

None. An oscilloscope or logic analyser on the `uo` and `uio[1:0]` pins is enough. An external function generator can be used as the clock.
