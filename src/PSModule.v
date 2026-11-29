//------------------------------------------------------------
// PSModule: probabilidades de la fuente de informacion
// Traduccion a Verilog de PSModule.vhd
//   EventCounter4 -> Y4CLK (1 ciclo de cada 4 de CLK)
//   registro      -> captura REGa (4 bits del PN) cuando Y4CLK = 1
//   ProbaSelec    -> Bitp = SelecP[registro]
// El vector se llama SelecP (en el VHDL era S) para no confundirlo
// con la entrada S (retroalimentacion) de cc_Module_2.
//------------------------------------------------------------

module tt_um_ppm16_PSModule #(
    parameter integer n = 16
)(
    input  wire         RST,     // reset asincrono, activo en alto
    input  wire         CLK,
    input  wire [3:0]   REGa,    // 4 bits del PN_Module
    input  wire [n-1:0] SelecP,  // vector de probabilidad
    output wire         Bitp,    // bit de informacion
    output wire         Y4CLK    // habilitacion del registro y del codificador
);

    wire [3:0] oReg3b;           // numero pseudoaleatorio registrado

    tt_um_ppm16_EventCounter4    EV3 (.RST(RST), .CLK(CLK), .Y(Y4CLK));
    tt_um_ppm16_registro #(.n(4)) REG (.clk(CLK), .rst(RST), .EN(Y4CLK), .D(REGa), .Q(oReg3b));
    tt_um_ppm16_ProbaSelec #(.n(n)) PS (.iMux(SelecP), .iselecR(oReg3b), .oBit(Bitp));

endmodule
