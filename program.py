from amaranth import Elaboratable, Module, Signal, Shape, Cat
from amaranth_boards.de1_soc import DE1SoCPlatform
from modules.main_module import MainModule

if __name__ == "__main__":
    DE1SoCPlatform().build(MainModule(), do_program=True)
