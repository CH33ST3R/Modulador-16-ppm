//------------------------------------------------------------
// PPM_16 v5: modulador 16-PPM para sistemas IR-UWB
// utilizando codificador convolucional (top del nucleo)
//
//   PN_Module (LFSR 24) --oRegCo[3:0]--> PSModule --Bitp, Y4CLK-->
//   cc_Module_2 --oArrBits--> decoder4_16 --> P2SRegister --> tx
//
// SelP elige la probabilidad de Bitp = 1 (vector SelecP):
//   00 -> 1/16   01 -> 1/8   10 -> 1/4   11 -> 1/2
// El bit de informacion sale siempre de la fuente interna (PN + PSModule).
// El circuito 4 (OPselector = 11) solo sale por oSLF; en ese modo
// oArrBits = 0000.
//------------------------------------------------------------

module tt_um_ppm16_PPM_16 (
    input  wire       CLK,         // reloj base
    input  wire       RST,         // reset asincrono, activo en alto
    input  wire [1:0] SelP,        // seleccion de probabilidad
    input  wire       S,           // activacion de la retroalimentacion
    input  wire [1:0] OPselector,  // seleccion del codificador
    output wire       Bitpro,      // bit de probabilidad que entra al codificador
    output wire       Y4CLK,       // habilitacion: 1 ciclo de cada 4 de CLK
    output wire [3:0] oArrBits,    // salida de los circuitos 1, 2 y 3 (va al decoder y al P2S)
    output wire [1:0] oSLF,        // salida del circuito 4 SLF: {z1, z2}
    output wire       tx,          // salida serial PPM (una ranura por ciclo de CLK)
    output wire       tx_done      // en alto durante la ultima ranura de cada simbolo
);

    /* verilator lint_off UNUSEDSIGNAL */
    wire [23:0] oRegCo;    // estado del LFSR de 24 bits (el PSModule usa [3:0])
    /* verilator lint_on UNUSEDSIGNAL */
    reg  [15:0] SelecP;    // vector de probabilidad
    wire        Bitp;      // bit de informacion del PSModule
    wire [15:0] oArr16;    // simbolo PPM de 16 ranuras

    always @(*) begin
        case (SelP)
            2'b00:   SelecP = 16'b0000000000000001;   // 1/16
            2'b01:   SelecP = 16'b0000000000000011;   // 1/8
            2'b10:   SelecP = 16'b0000000000001111;   // 1/4
            default: SelecP = 16'b0000000011111111;   // 1/2
        endcase
    end

    tt_um_ppm16_PN_Module #(.n(24)) PN (.CLK(CLK), .RST(RST), .REG(oRegCo));

    tt_um_ppm16_PSModule PS2 (
        .RST    (RST),
        .CLK    (CLK),
        .REGa   (oRegCo[3:0]),
        .SelecP (SelecP),
        .Bitp   (Bitp),
        .Y4CLK  (Y4CLK)
    );

    assign Bitpro = Bitp;

    tt_um_ppm16_cc_Module_2 CC2 (
        .CLK        (CLK),
        .RST        (RST),
        .Bitp       (Bitp),
        .S          (S),
        .OPselector (OPselector),
        .Y4CLK      (Y4CLK),
        .oReg       (oArrBits),
        .oSLF       (oSLF)
    );

    tt_um_ppm16_decoder4_16 DEC (.iArr4(oArrBits), .oArr16(oArr16));

    tt_um_ppm16_P2SRegister P2S (
        .CLK          (CLK),
        .RST          (RST),
        .din          (oArr16),
        .tx_done_tick (tx_done),
        .tx           (tx)
    );

endmodule
