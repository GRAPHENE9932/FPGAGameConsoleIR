from amaranth import Elaboratable, Module, Signal, Memory, ReadPort
from amaranth.build import Platform

class MapROM(Elaboratable):
    MAP = [
        "# # # # ",
        "        ",
        " # # # #",
        "        ",
        "        ",
        "        ",
        "        ",
        "        ",
    ]

    def __init__(self, width: int, height: int, ports: int):
        assert(width == 8 and height == 8)

        # Inputs:
        self.x = [Signal(shape=width.bit_length(), name=f"x_{i}") for i in range(ports)]
        self.y = [Signal(shape=height.bit_length(), name=f"y_{i}") for i in range(ports)]
        # Outputs:
        self.block_present = [Signal(shape=1, name=f"block_present_{i}") for i in range(ports)]
        # Internal:
        self._width = width
        self._height = height
        self._ports = ports

    def _calc_rom(self) -> list[int]:
        res: list[int] = []

        for row in range(self._width):
            for col in range(self._height):
                res.append(1 if self.MAP[row][col] == "#" else 0)

        return res

    def elaborate(self, platform: Platform) -> Module:
        m = Module()

        rom_values: list[int] = self._calc_rom()
        m.submodules.memory = memory = Memory(width=1, depth=self._width*self._height,
                                              init=rom_values)

        for i in range(self._ports):
            rd_port: ReadPort = memory.read_port(domain="sync")
            addr: Signal = Signal((self._width * self._height).bit_length())

            m.d.comb += addr.eq(self.y[i] * self._width + self.x[i])
            m.d.comb += rd_port.en.eq(1)
            m.d.comb += rd_port.addr.eq(addr)
            m.d.comb += self.block_present[i].eq(rd_port.data)

        return m
