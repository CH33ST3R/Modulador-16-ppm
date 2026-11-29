/*
 * Copyright (c) 2026 Adan Cruz Pena, Dr. Aldo Eleazar Perez Ramos
 * SPDX-License-Identifier: Apache-2.0
 *
 * 16-PPM Modulator for IR-UWB Systems Using a Convolutional Encoder.
 * Tiny Tapeout wrapper for the core tt_um_ppm16_PPM_16 (v5, Silicluster v3).
 * Original code shared by Dr. Aldo Eleazar Perez Ramos.
 * Every module name starts with tt_um_ppm16.
 *
 * Inputs (ui_in):
 *   ui[0] SelP[0]     probability of Bitp = 1:
 *   ui[1] SelP[1]       00 = 1/16, 01 = 1/8, 10 = 1/4, 11 = 1/2
 *   ui[2] S           enables the encoder feedback
 *   ui[3] OPsel[0]    circuit: 00 = C1, 01 = C2, 10 = C3, 11 = C4 (SLF)
 *   ui[4] OPsel[1]
 *   ui[7:5]           unused
 * Outputs (uo_out):
 *   uo[3:0] oArrBits  word of circuits 1 to 3 (pulse slot)
 *   uo[4]   z2        oSLF[0], circuit 4
 *   uo[5]   z1        oSLF[1], circuit 4
 *   uo[6]   tx        16-PPM serial output (one slot per clk cycle)
 *   uo[7]   tx_done   high during the last slot (15) of each symbol
 * Bidirectional (always outputs on uio[1:0]):
 *   uio[0]  Bitpro    information bit entering the encoder
 *   uio[1]  Y4CLK     one-cycle pulse every 4 cycles
 *   uio[7:2] unused (set as inputs)
 *
 * The Tiny Tapeout rst_n is active low; the core uses an active-high RST.
 */

`default_nettype none

module tt_um_ppm16 (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire [3:0] oArrBits;
  wire [1:0] oSLF;
  wire       Bitpro, Y4CLK, tx, tx_done;

  tt_um_ppm16_PPM_16 core (
      .CLK        (clk),
      .RST        (~rst_n),
      .SelP       (ui_in[1:0]),
      .S          (ui_in[2]),
      .OPselector (ui_in[4:3]),
      .Bitpro     (Bitpro),
      .Y4CLK      (Y4CLK),
      .oArrBits   (oArrBits),
      .oSLF       (oSLF),
      .tx         (tx),
      .tx_done    (tx_done)
  );

  assign uo_out  = {tx_done, tx, oSLF, oArrBits};
  assign uio_out = {6'b000000, Y4CLK, Bitpro};
  assign uio_oe  = 8'b00000011;

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, ui_in[7:5], uio_in, 1'b0};

endmodule
