"""Genera los archivos de prueba a partir de la lista de casos (resultados esperados escritos a mano
y verificados contra el modelo de referencia en Python).

Salidas:
  tests/cases.vh          llamadas a tareas para tb/tb_cases.v
  tests/prog.hex          programa para la memoria de instrucciones (tb/tb_program.v)
  tests/regs_init.hex     estado inicial del banco de registros
  tests/dmem_init.hex     precarga de la memoria de datos
  tests/prog_expected.vh  comprobaciones del estado final del programa
  docs/cases.json         datos para el reporte web
Uso:  python3 tools/gen_tests.py   (desde la raiz del proyecto)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from mips import CPU, assemble, assemble_program, ctrl_bits, CTRL_FIELDS, CTRL, FUNCTS, M32  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 0xFFFFFFFD  # -3

# (asm, pc0, regs_iniciales, mem_inicial{dir_byte:valor}, regs_esperados, mem_esperada, pc_esperado, nota)
CASES = [
    ("add $t2,$t0,$t1",   0x00, {8: 5, 9: 7},               {}, {10: 12},          {}, 0x04, "Suma 5 + 7 = 12"),
    ("sub $t2,$t0,$t1",   0x00, {8: 5, 9: 7},               {}, {10: 0xFFFFFFFE},  {}, 0x04, "Resta 5 - 7 = -2 (complemento a 2)"),
    ("slt $t2,$t0,$t1",   0x00, {8: N, 9: 2, 10: 99},       {}, {10: 1},           {}, 0x04, "Comparacion verdadera con signo: -3 < 2"),
    ("slt $t2,$t0,$t1",   0x00, {8: 2, 9: N, 10: 99},       {}, {10: 0},           {}, 0x04, "Comparacion falsa con signo: 2 < -3 es falso (sin signo seria verdadero)"),
    ("or $t2,$t0,$t1",    0x00, {8: 0x0F0F0F0F, 9: 0x00FF00FF}, {}, {10: 0x0FFF0FFF}, {}, 0x04, "OR bit a bit"),
    ("and $t2,$t0,$t1",   0x00, {8: 0x0F0F0F0F, 9: 0x00FF00FF}, {}, {10: 0x000F000F}, {}, 0x04, "AND bit a bit"),
    ("addi $t0,$t1,-4",   0x00, {9: 10},                    {}, {8: 6},            {}, 0x04, "Inmediato negativo: 10 + (-4) = 6"),
    ("slti $t0,$t1,-1",   0x00, {9: 0xFFFFFFFB},            {}, {8: 1},            {}, 0x04, "slti verdadero con inmediato negativo: -5 < -1"),
    ("slti $t0,$t1,-1",   0x00, {9: 3, 8: 99},              {}, {8: 0},            {}, 0x04, "slti falso: 3 < -1 es falso"),
    ("andi $t0,$t1,0x8FF0", 0x00, {9: 0xFFFFFFFF},          {}, {8: 0x00008FF0},   {}, 0x04, "Bit 15 = 1: extension con ceros (con signo daria 0xFFFF8FF0)"),
    ("ori $t0,$t1,0x8001", 0x00, {9: 0x10000000},           {}, {8: 0x10008001},   {}, 0x04, "Bit 15 = 1: extension con ceros (con signo daria 0xFFFF8001)"),
    ("sw $t0,8($t1)",     0x00, {8: 0xDEADBEEF, 9: 0x10},   {}, {},                {0x18: 0xDEADBEEF}, 0x04, "Direccion = 0x10 + 8 = 0x18"),
    ("sw $t0,-4($t1)",    0x00, {8: 0x01020304, 9: 0x20},   {}, {},                {0x1C: 0x01020304}, 0x04, "Desplazamiento negativo: 0x20 - 4 = 0x1C"),
    ("lw $t0,4($t1)",     0x00, {9: 8},                     {0x0C: 0x12345678}, {8: 0x12345678}, {}, 0x04, "Direccion = 8 + 4 = 0x0C"),
    ("lw $t0,-8($t1)",    0x00, {9: 0x20},                  {0x18: 0xAABBCCDD}, {8: 0xAABBCCDD}, {}, 0x04, "Desplazamiento negativo: 0x20 - 8 = 0x18"),
    ("beq $t0,$t1,3",     0x20, {8: 9, 9: 9},               {}, {},                {}, 0x30, "beq tomado: 0x20 + 4 + 4*3 = 0x30"),
    ("beq $t0,$t1,3",     0x20, {8: 1, 9: 2},               {}, {},                {}, 0x24, "beq no tomado: PC + 4"),
    ("beq $t0,$t1,-2",    0x40, {8: 7, 9: 7},               {}, {},                {}, 0x3C, "beq tomado hacia atras: 0x40 + 4 - 8 = 0x3C"),
    ("j 0x40",            0x10, {},                         {}, {},                {}, 0x100, "Salto: {PC+4[31:28], indice, 00} = 0x00000100"),
    ("j 0x20",     0x10000008, {},                          {}, {},                {}, 0x10000080, "Salto con bits altos de PC+4 = 0x1: destino 0x10000080"),
    ("add $zero,$t0,$t1", 0x00, {8: 5, 9: 7},               {}, {0: 0},            {}, 0x04, "Escritura en $zero descartada"),
    ("addi $zero,$zero,5", 0x00, {},                        {}, {0: 0},            {}, 0x04, "Escritura en $zero descartada (formato I)"),
]

PROGRAM = """
        addi $t0,$zero,5        # t0 = 5
        addi $t1,$zero,-3       # t1 = -3
        add  $t2,$t0,$t1        # t2 = 2
        sub  $t3,$t0,$t1        # t3 = 8
        slt  $t4,$t1,$t0        # t4 = 1
        and  $t5,$t0,$s0        # s0 precargado = 12 -> t5 = 4
        or   $t6,$t0,$s0        # t6 = 13
        ori  $t7,$zero,0x8001   # t7 = 0x8001
        andi $s1,$t7,0xFF00     # s1 = 0x8000
        slti $s2,$t1,0          # s2 = 1
        sw   $t3,0($s3)         # s3 precargado = 0x20 -> mem[0x20] = 8
        lw   $s4,0($s3)         # s4 = 8
        lw   $s7,64($zero)      # s7 = dato precargado 0xCAFEF00D
        beq  $t3,$s4,salta      # tomado
        addi $s5,$zero,99       # se salta
salta:  beq  $t0,$t1,nunca      # no tomado
        j    fin
nunca:  addi $s5,$zero,77       # no se ejecuta
        addi $s5,$zero,66       # no se ejecuta
fin:    addi $s6,$zero,1
alto:   j    alto
""".strip().splitlines()

REGS_INIT = {16: 12, 19: 0x20}      # $s0, $s3
DMEM_INIT = {0x40: 0xCAFEF00D}      # direccion de byte -> valor
PROG_CYCLES = 24


def h32(v):
    return f"32'h{v & M32:08X}"


def main():
    cases_json, vh = [], []
    for n, (asm, pc0, regs, mem, eregs, emem, epc, note) in enumerate(CASES, 1):
        word, mnem = assemble(asm, pc0)
        assert len(asm) <= 40
        # ---- verificacion cruzada contra el modelo de referencia ----
        cpu = CPU()
        cpu.pc = pc0
        cpu.imem[(pc0 >> 2) & 0xFF] = word
        for r, v in regs.items():
            cpu.regs[r] = v
        for a, v in mem.items():
            cpu.dmem[a >> 2] = v
        before = list(cpu.regs)
        cpu.step()
        assert cpu.pc == epc, (n, asm, hex(cpu.pc), hex(epc))
        for r in range(32):
            want = eregs.get(r, before[r])
            assert cpu.regs[r] == want, (n, asm, f"reg {r}", hex(cpu.regs[r]), hex(want))
        for a, v in emem.items():
            assert cpu.dmem.get(a >> 2) == v, (n, asm, "mem", hex(a))
        # ---- salida ----
        ctrl = ctrl_bits(mnem)
        key = "R" if mnem in FUNCTS else mnem
        vh.append(f"// ---- Caso {n}: {asm} ----")
        vh.append(f'begin_case({n}, "{asm}", {h32(pc0)}, {h32(word)}, 12\'b{ctrl});')
        for r, v in regs.items():
            vh.append(f"set_reg(5'd{r}, {h32(v)});")
        for a, v in mem.items():
            vh.append(f"set_mem({h32(a)}, {h32(v)});")
        vh.append("run_case;")
        for r, v in eregs.items():
            vh.append(f"check_reg(5'd{r}, {h32(v)});")
        for a, v in emem.items():
            vh.append(f"check_mem({h32(a)}, {h32(v)});")
        vh.append(f"check_pc({h32(epc)});")
        vh.append("end_case;\n")
        fmt = "J" if mnem == "j" else ("R" if mnem in FUNCTS else "I")
        t = CTRL[key]
        cases_json.append({
            "id": n, "asm": asm, "mnem": mnem, "fmt": fmt, "pc0": pc0, "instr": word,
            "ctrl": ctrl, "ctrl_named": dict(zip(CTRL_FIELDS + ["ALUOp"], [*t[:9], format(t[9], "03b")])),
            "regs": {str(k): v for k, v in regs.items()}, "mem": {str(k): v for k, v in mem.items()},
            "eregs": {str(k): v for k, v in eregs.items()}, "emem": {str(k): v for k, v in emem.items()},
            "epc": epc, "note": note,
        })
    write("tests/cases.vh", "\n".join(vh) + "\n")

    # ---- programa completo ----
    prog = assemble_program(PROGRAM)
    write("tests/prog.hex", "".join(f"{w:08x}\n" for _, w, _ in prog))
    regs_hex = [REGS_INIT.get(i, 0) for i in range(32)]
    write("tests/regs_init.hex", "".join(f"{v:08x}\n" for v in regs_hex))
    write("tests/dmem_init.hex", "".join(f"@{a >> 2:X}\n{v:08x}\n" for a, v in DMEM_INIT.items()))

    cpu = CPU()
    cpu.load_program(prog)
    cpu.regs = list(regs_hex)
    for a, v in DMEM_INIT.items():
        cpu.dmem[a >> 2] = v
    trace = []
    for _ in range(PROG_CYCLES):
        pc = cpu.pc
        cpu.step()
        trace.append(pc)
    exp = [f"// Estado final esperado tras {PROG_CYCLES} ciclos (modelo de referencia en Python)"]
    for r in range(32):
        exp.append(f"check_reg(5'd{r}, {h32(cpu.regs[r])});")
    exp.append(f"check_mem({h32(0x20)}, {h32(cpu.dmem.get(0x20 >> 2, 0))});")
    exp.append(f"check_pc({h32(cpu.pc)});")
    write("tests/prog_expected.vh", "\n".join(exp) + "\n")

    write("docs/cases.json", json.dumps({
        "cases": cases_json,
        "program": [{"pc": pc, "instr": w, "asm": t} for pc, w, t in prog],
        "regs_init": {str(k): v for k, v in REGS_INIT.items()},
        "dmem_init": {str(k): v for k, v in DMEM_INIT.items()},
        "prog_cycles": PROG_CYCLES,
        "prog_final_regs": {str(i): v for i, v in enumerate(cpu.regs) if v},
        "prog_final_pc": cpu.pc,
        "prog_final_mem": {str(a << 2): v for a, v in cpu.dmem.items()},
    }, indent=1))
    print(f"OK: {len(CASES)} casos verificados contra el modelo; programa de {len(prog)} instrucciones.")
    print("Estado final del programa:", {f"r{i}": hex(v) for i, v in enumerate(cpu.regs) if v}, "PC", hex(cpu.pc))


def write(rel, text):
    with open(os.path.join(ROOT, rel), "w") as f:
        f.write(text)


if __name__ == "__main__":
    main()
