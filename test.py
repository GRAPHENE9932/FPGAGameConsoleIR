from amaranth import Elaboratable
from modules.shift_register import ShiftRegister
from modules.infrared_rx import InfraredRX
from modules.renderer import RendererWithMemory
from amaranth.back import verilog
import subprocess
import os

VERILATOR_EXE = "verilator"
MAKE_EXE = "make"
BEAR_EXE = "bear"

GEN_COMPILE_COMMANDS = True
VERILOG_DIR = "build_verilog"
VERILATOR_DIR = "build_verilator"

def run_test(module: Elaboratable, ports: list, name: str) -> None:
    code_v = verilog.convert(module, name=name, ports=ports)
    os.makedirs(VERILOG_DIR, exist_ok=True)
    with open(f"{VERILOG_DIR}/{name}.v", "w") as file:
        file.write(code_v)

    subprocess.run([VERILATOR_EXE, "--cc", f"{VERILOG_DIR}/{name}.v",
                    "--exe", f"testbenches/{name}.cpp",
                    "--top-module", name,
                    "--Mdir", VERILATOR_DIR,
                    "-Wno-lint", "-Wno-style", "-Wno-fatal",
                    "-CFLAGS", "-std=c++23",
                    "-LDFLAGS", "-lSDL3"],
                    check=True)

    if GEN_COMPILE_COMMANDS:
        subprocess.run([BEAR_EXE, "--",
                        MAKE_EXE, f"--directory={VERILATOR_DIR}", "-f", f"V{name}.mk"],
                        check=True)
    else:
        subprocess.run([MAKE_EXE, f"--directory={VERILATOR_DIR}", "-f", f"V{name}.mk"],
                       check=True)

    subprocess.run([f"{VERILATOR_DIR}/V{name}"], check=True)

if __name__ == "__main__":
    rendmem = RendererWithMemory(320, 240)
    run_test(rendmem, [rendmem.fb_rd_addr, rendmem.fb_rd_en, rendmem.fb_rd_data], "renderer_with_memory")

    sr = ShiftRegister(32)
    run_test(sr, [sr.bit_in, sr.shift_en, sr.value], "shift_register")

    ir_rx = InfraredRX()
    run_test(ir_rx, [ir_rx.ir_signal, ir_rx.cur_code, ir_rx.active, ir_rx.debug], "infrared_rx")
