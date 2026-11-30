## How it works

**16-PPM Transmitter for IR-UWB Systems with Configurable SLS-Free and SLF-Free Convolutional Encoders.** 

The transmitter architecture consists of the following processing stages:

1. **PN source.** A 24-bit linear feedback shift register (LFSR) generates a pseudo-random binary sequence and incorporates a lock-up detection mechanism that injects a logic '1' after reset to prevent the all-zero state.

2. **Probability selector (PSModule).** Every four clock cycles, triggered by Y4CLK, four LFSR bits are registered and used as an index into a predefined 16-bit vector. The SelP signal determines the number of logic '1's in this vector, allowing the information bit (Bitpro) to take a logic '1' value with a nominal probability of 1/16, 1/8, 1/4, or 1/2. The information bit is generated exclusively by this internal source.

3. **Convolutional encoder.** The encoder updates its state on each Y4CLK pulse and supports four circuit configurations, selected through OPsel. The feedback path is enabled through the control signal S.
	* Circuits 1–3: Generate a 4-bit output word (ArrBits) that determines the pulse position within the 16-PPM symbol.
	* Circuit 4: Implements a rate-1/2 recursive convolutional encoder with feedforward generator polynomials (27, 31) and a feedback polynomial (23), all expressed in octal notation. The encoded outputs are available exclusively through SLF_z1 and SLF_z2. In this configuration, ArrBits is set to 0000.

4. **4-to-16 decoder and parallel-to-serial register.** The 4-bit word is mapped to a 16-slot PPM symbol containing a single active slot. The resulting symbol is transmitted serially through TX, one slot per clock cycle, starting with the least significant bit (LSB). The TX_DONE signal is asserted during the last slot (slot 15), and the next symbol is loaded into the shift register at the corresponding clock edge.

The Y4CLK signal is a single-clock-cycle pulse generated every four clock cycles. Every fourth Y4CLK pulse coincides with the assertion of TX_DONE. Consequently, the convolutional encoder processes four information bits per 16-slot PPM symbol, and the 4-bit output word corresponding to the fourth information bit determines the transmitted pulse position.
References -> [1] https://doi.org/10.3390/electronics11213496 [2] https://doi.org/10.1002/tee.22178

## How to test

1. Set the clock frequency to 10 MHz or lower and apply an active-low reset pulse to rst_n.
2. Configure the transmitter using the ui input switches according to the following table:

| Input | Function |
|-------|----------|
| 'SelP1 SelP0' | Information-bit probability selection: 00 = 1/16, 01 = 1/8, 10 = 1/4, 11 = 1/2 |
| 'S' | Convolutional encoder feedback control: 0 = disabled, 1 = enabled |
| 'OPsel1 OPsel0' | Encoder configuration selection: 00 = Circuit 1, 01 = Circuit 2, 10 = Circuit 3, 11 = Circuit 4 (SLF) |

3. Monitor the TX and TX_DONE signals using an oscilloscope or logic analyzer. Exactly one pulse should appear within each 16-slot frame, at the position determined by ArrBits, except for the first frame immediately following reset, which contains no pulse.

4. Verify the repeatability of the transmitted sequence. Since the PN generator restarts after every reset, the output sequence is deterministic for a given configuration. For example, with SelP = 11, S = 1, and Circuit 1 selected, the first eight non-empty symbols following reset contain pulses at slot positions 8, 11, 8, 4, 1, 4, 9, and 14, respectively.

5. Verify the selected information-bit probability by sampling Bitpro at each Y4CLK pulse and calculating the ratio of logic '1's to the total number of samples over a sufficiently long observation interval.

The cocotb testbench in `test/` compares every output against a cycle-accurate reference model.

## External hardware

None. An oscilloscope or logic analyser on the `uo` and `uio[1:0]` pins is enough. An external function generator can be used as the clock.
