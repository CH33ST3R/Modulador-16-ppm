# SPDX-FileCopyrightText: © 2026 Adan Cruz Pena, Dr. Aldo Eleazar Perez Ramos
# SPDX-License-Identifier: Apache-2.0
#
# Testbench de cocotb para tt_um_ppm16:
# modulador 16-PPM para sistemas IR-UWB utilizando codificador convolucional.
#
# Un modelo de referencia ciclo a ciclo (PN de 24 bits + PSModule +
# codificador + P2S) se compara en cada flanco de bajada con TODAS las
# salidas: uo_out (oArrBits, z2, z1, tx, tx_done) y uio_out[1:0]
# (Bitpro, Y4CLK). Solo usa los puertos del tile, asi que sirve igual
# para la simulacion RTL y para la de compuertas (GL test).
#
# Pruebas:
#   test_circuitos       Los 4 circuitos con y sin retroalimentacion.
#   test_ppm             Un pulso por simbolo en la ranura de oArrBits.
#   test_probabilidad    P(Bitp = 1) cerca de 1/16, 1/8, 1/4 y 1/2.
#   test_aleatoria       Cambia todas las entradas al azar, con resets.

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

T_NS = 100  # 10 MHz, igual que la v5


# ----------------------------------------------------------------------
# Modelo de referencia
# ----------------------------------------------------------------------
class Entradas:
    def __init__(self, selp=3, s=1, op=0, extra=0):
        self.selp, self.s, self.op = selp, s, op
        self.extra = extra   # ui[7:5], sin uso

    def ui(self):
        return self.selp | (self.s << 2) | (self.op << 3) | (self.extra << 5)


class Modelo:
    UMBRAL = (1, 2, 4, 8)  # k unos en SelecP -> Bitp = 1 cuando REGa < k

    def __init__(self):
        self.reset()

    def reset(self):
        self.pn = 0        # LFSR de 24 bits
        self.carry = 0     # aZero
        self.rega = 0      # registro del PSModule
        self.cnt = 0       # EventCounter4 (Y4CLK cuando cnt = 3)
        self.r3 = 0        # USR3
        self.r4 = 0        # USR4: bit0 = D, bit1 = D^2, bit2 = D^3, bit3 = D^4
        self.n = 0         # ranura del P2S
        self.b = 0         # simbolo en transmision

    @staticmethod
    def _bit(x, i):
        return (x >> i) & 1

    def salidas(self, e):
        """Salidas combinacionales con el estado actual y las entradas e."""
        b = self._bit
        y4 = int(self.cnt == 3)
        tx_done = int(self.n == 15)
        bitp = int(self.rega < self.UMBRAL[e.selp])
        r3, r4, s = self.r3, self.r4, e.s
        slf = 0
        if e.op == 0:
            rbit = (bitp ^ b(r3, 2) ^ b(r3, 1) ^ b(r3, 0)) if s else bitp
            reg = (r3 << 1) | rbit
        elif e.op == 1:
            rbit = (b(r4, 3) ^ bitp) if s else bitp
            reg = ((rbit ^ b(r4, 2)) << 3) | (b(r4, 0) << 2) | (b(r4, 1) << 1) | b(r4, 3)
        elif e.op == 2:
            rbit = (b(r4, 3) ^ b(r4, 2) ^ bitp) if s else bitp
            reg = (((rbit ^ b(r4, 0)) << 3) | (b(r4, 1) << 2) |
                   ((b(r4, 2) ^ rbit) << 1) | (b(r4, 3) ^ rbit))
        else:
            # Circuito 4 SLF: fb (23)8, ff (27,31)8
            rbit = (bitp ^ b(r4, 2) ^ b(r4, 3)) if s else bitp
            z1 = rbit ^ b(r4, 1) ^ b(r4, 2) ^ b(r4, 3)
            z2 = rbit ^ b(r4, 0) ^ b(r4, 3)
            slf = (z1 << 1) | z2
            reg = 0
        return dict(y4=y4, tx_done=tx_done, bitp=bitp, rbit=rbit,
                    reg=reg, slf=slf, tx=self.b & 1)

    def paso(self, e):
        """Flanco de subida de clk con las entradas e."""
        o = self.salidas(e)
        fb = self._bit(self.pn, 0) ^ self._bit(self.pn, 1) ^ self._bit(self.pn, 2) ^ self._bit(self.pn, 7)
        pn_viejo = self.pn
        self.pn = ((self.carry | fb) << 23) | (self.pn >> 1)
        self.carry = int(pn_viejo == 0)
        self.cnt = (self.cnt + 1) & 3
        if o["y4"]:
            self.rega = pn_viejo & 0xF
            self.r3 = ((self.r3 << 1) | o["rbit"]) & 0x7
            self.r4 = ((self.r4 << 1) | o["rbit"]) & 0xF
        if self.n == 15:
            self.n = 0
            self.b = 1 << o["reg"]
        else:
            self.n += 1
            self.b >>= 1
        return o

    def uo(self, e):
        o = self.salidas(e)
        return (o["tx_done"] << 7) | (o["tx"] << 6) | (o["slf"] << 4) | o["reg"]

    def uio(self, e):
        o = self.salidas(e)
        return (o["y4"] << 1) | o["bitp"]


# ----------------------------------------------------------------------
# Banco de prueba
# ----------------------------------------------------------------------
class Banco:
    def __init__(self, dut):
        self.dut = dut
        self.m = Modelo()
        self.e = Entradas()
        self.ciclos = 0
        self.fallas = 0
        self.pulsos = []     # ranuras con pulso en el simbolo actual
        self.simbolos = []   # [(ranuras con pulso, palabra cargada), ...]
        self.palabra = None  # palabra que se esta transmitiendo

    async def iniciar(self):
        dut = self.dut
        cocotb.start_soon(Clock(dut.clk, T_NS, unit="ns").start())
        dut.ena.value = 1
        dut.uio_in.value = 0
        await self.reiniciar(self.e)

    async def reiniciar(self, e):
        """Reset (rst_n = 0) durante 2 ciclos con las entradas e."""
        dut = self.dut
        await FallingEdge(dut.clk)
        self.e = e
        dut.ui_in.value = e.ui()
        dut.rst_n.value = 0
        await ClockCycles(dut.clk, 2)
        await FallingEdge(dut.clk)
        dut.rst_n.value = 1
        self.m.reset()
        self.pulsos, self.simbolos, self.palabra = [], [], None

    def _leer(self, senal):
        v = senal.value
        if not v.is_resolvable:
            return None
        return v.to_unsigned()

    async def ciclo(self, e):
        """Aplica e en el flanco de bajada, espera un ciclo y revisa salidas."""
        dut = self.dut
        self.e = e
        dut.ui_in.value = e.ui()
        o = self.m.paso(e)
        if o["tx"]:
            self.pulsos.append(self.m.n - 1 if self.m.n else 15)
        if o["tx_done"]:
            self.simbolos.append((self.pulsos, self.palabra))
            self.pulsos = []
            self.palabra = o["reg"]   # palabra que carga el P2S en este flanco
        await FallingEdge(dut.clk)
        self.ciclos += 1
        uo, uio, oe = self._leer(dut.uo_out), self._leer(dut.uio_out), self._leer(dut.uio_oe)
        ref_uo, ref_uio = self.m.uo(e), self.m.uio(e)
        if uo != ref_uo or uio is None or (uio & 3) != ref_uio or oe != 0b00000011:
            self.fallas += 1
            if self.fallas <= 10:
                dut._log.error(
                    f"FALLA ciclo {self.ciclos} ui={e.ui():08b} | uo={uo} uio={uio} oe={oe} "
                    f"| ref uo={ref_uo:08b} uio[1:0]={ref_uio:02b}")
        return o


@cocotb.test()
async def test_circuitos(dut):
    """Los 4 circuitos, con y sin retroalimentacion, contra el modelo."""
    tb = Banco(dut)
    await tb.iniciar()
    for op in range(4):
        for s in (1, 0):
            e = Entradas(selp=3, s=s, op=op)
            await tb.reiniciar(e)
            for _ in range(16 * 64):          # 64 simbolos
                await tb.ciclo(e)
            dut._log.info(f"C{op + 1} S={s}: {len(tb.simbolos)} simbolos revisados")
    assert tb.fallas == 0, f"{tb.fallas} ciclos con salidas distintas al modelo"


@cocotb.test()
async def test_ppm(dut):
    """Cada simbolo lleva un solo pulso, en la ranura que indica oArrBits."""
    tb = Banco(dut)
    await tb.iniciar()
    for op in range(3):
        e = Entradas(selp=3, s=1, op=op)
        await tb.reiniciar(e)
        for _ in range(16 * 40):
            await tb.ciclo(e)
        primero, _ = tb.simbolos[0]
        assert primero == [], "el primer simbolo despues del reset debe ir vacio"
        for pulsos, palabra in tb.simbolos[1:]:
            assert pulsos == [palabra], f"C{op + 1}: pulso en {pulsos}, se esperaba ranura {palabra}"
        ranuras = [p[0] for p, _ in tb.simbolos[1:9]]
        dut._log.info(f"C{op + 1} S=1: primeras ranuras {ranuras}")
    assert tb.fallas == 0, f"{tb.fallas} ciclos con salidas distintas al modelo"


@cocotb.test()
async def test_probabilidad(dut):
    """P(Bitp = 1) cerca de 1/16, 1/8, 1/4 y 1/2."""
    tb = Banco(dut)
    await tb.iniciar()
    nbits = 2048
    for selp, p_obj in enumerate((1 / 16, 1 / 8, 1 / 4, 1 / 2)):
        e = Entradas(selp=selp, s=1, op=2)
        await tb.reiniciar(e)
        unos = cuenta = 0
        while cuenta < nbits:
            o = await tb.ciclo(e)
            if o["y4"]:               # bit que toma el codificador
                unos += o["bitp"]
                cuenta += 1
        p = unos / nbits
        dut._log.info(f"SelP={selp:02b}: objetivo {p_obj:.4f}, medida {unos}/{nbits} = {p:.4f}")
        sigma = (p_obj * (1 - p_obj) / nbits) ** 0.5
        assert abs(p - p_obj) < 5 * sigma, f"probabilidad fuera de rango: {p:.4f}"
    assert tb.fallas == 0, f"{tb.fallas} ciclos con salidas distintas al modelo"


@cocotb.test()
async def test_aleatoria(dut):
    """Todas las entradas al azar (incluidas las sin uso), revisando cada ciclo."""
    rnd = random.Random(2026)
    tb = Banco(dut)
    await tb.iniciar()
    e = Entradas()
    for k in range(12000):
        if k % 96 == 0:
            e = Entradas(selp=rnd.getrandbits(2), s=int(rnd.random() < 0.75),
                         op=rnd.getrandbits(2))
            # ui[7:5] y uio_in no se usan: no deben cambiar nada
            dut.uio_in.value = rnd.getrandbits(8)
        if k % 2000 == 1000:
            await tb.reiniciar(e)
        e = Entradas(selp=e.selp, s=e.s, op=e.op, extra=rnd.getrandbits(3))
        await tb.ciclo(e)
    dut._log.info(f"{tb.ciclos} ciclos revisados")
    assert tb.fallas == 0, f"{tb.fallas} ciclos con salidas distintas al modelo"
