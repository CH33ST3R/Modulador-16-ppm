![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# Modulador 16-PPM para sistemas IR-UWB utilizando codificador convolucional

Proyecto para la convocatoria **IEEE Open Silicon** (Tiny Tapeout, shuttle GlobalFoundries GF180, TTGF26c).
Autores: Adán Cruz Peña y Dr. Aldo Eleazar Pérez Ramos, quien compartió los códigos originales.

Es el mismo modulador `PPM_16` v5 enviado a Silicluster v3, sin cambios en su lógica. El bit de información sale siempre de la fuente interna (PN + PSModule).

- Hoja de datos del proyecto: [docs/info.md](docs/info.md)
- Top del tile: `tt_um_ppm16` (`src/project.v`), 1x1, reloj de 10 MHz.
- Todos los módulos llevan el prefijo `tt_um_ppm16` (por ejemplo `tt_um_ppm16_cc_Module_2`).

## Archivos

| Archivo | Contenido |
|---|---|
| `src/project.v` | Envoltura de Tiny Tapeout: pines `ui/uo/uio`, `rst_n` (activo en bajo) → `RST` |
| `src/PPM_16.v` | `tt_um_ppm16_PPM_16`, top del núcleo: PN + PSModule + codificador + decoder + P2S |
| `src/PN_Module.v`, `ShiftRegister.v`, `aZero.v` | LFSR de 24 bits (tomas 0, 1, 2, 7) |
| `src/PSModule.v`, `EventCounter4.v`, `registro.v`, `ProbaSelec.v` | Fuente con probabilidad seleccionable y `Y4CLK` |
| `src/cc_Module_2.v`, `Register3Bits.v` | Codificador convolucional (circuitos 1 a 4) |
| `src/decoder4_16.v`, `P2SRegister.v` | Símbolo de 16 ranuras y salida serial |
| `test/test.py` | Testbench de cocotb con modelo de referencia ciclo a ciclo (RTL y GL) |

## Pines

| Pin | Señal | | Pin | Señal |
|---|---|---|---|---|
| ui[1:0] | SelP[1:0] | | uo[3:0] | oArrBits[3:0] |
| ui[2] | S | | uo[4] | oSLF[0] (z2) |
| ui[4:3] | OPselector[1:0] | | uo[5] | oSLF[1] (z1) |
| ui[7:5] | sin uso | | uo[6] | tx |
| | | | uo[7] | tx_done |
| | | | uio[0] | Bitpro (salida) |
| | | | uio[1] | Y4CLK (salida) |

## Simulación local

```sh
cd test
make -B            # RTL
```

Debe terminar con `TESTS=4 PASS=4 FAIL=0`.
