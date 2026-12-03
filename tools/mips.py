"""Ensamblador y modelo de referencia (en Python) del MIPS monociclo de 13 instrucciones.

Sirve para: (1) calcular el codigo maquina de cada instruccion, (2) calcular los
resultados esperados de forma independiente del Verilog y (3) generar los archivos
de prueba. Direcciones de memoria: palabras de 32 bits, indice = direccion/4 (256 palabras).
"""

M32 = 0xFFFFFFFF

REG_NAMES = {"zero": 0, "at": 1, "v0": 2, "v1": 3, "a0": 4, "a1": 5, "a2": 6, "a3": 7,
             "k0": 26, "k1": 27, "gp": 28, "sp": 29, "fp": 30, "ra": 31}
for i in range(8):
    REG_NAMES[f"t{i}"] = 8 + i
    REG_NAMES[f"s{i}"] = 16 + i
REG_NAMES["t8"], REG_NAMES["t9"] = 24, 25

OPCODES = {"addi": 0b001000, "slti": 0b001010, "andi": 0b001100, "ori": 0b001101,
           "lw": 0b100011, "sw": 0b101011, "beq": 0b000100, "j": 0b000010}
FUNCTS = {"add": 0b100000, "sub": 0b100010, "and": 0b100100, "or": 0b100101, "slt": 0b101010}

# Bus de controles: RegDst, ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, ExtOp, ALUOp(3)
CTRL_FIELDS = ["RegDst", "ALUSrc", "MemtoReg", "RegWrite", "MemRead", "MemWrite", "Branch", "Jump", "ExtOp"]
CTRL = {
    "R":    (1, 0, 0, 1, 0, 0, 0, 0, 0, 0b010),
    "addi": (0, 1, 0, 1, 0, 0, 0, 0, 0, 0b000),
    "slti": (0, 1, 0, 1, 0, 0, 0, 0, 0, 0b011),
    "andi": (0, 1, 0, 1, 0, 0, 0, 0, 1, 0b100),
    "ori":  (0, 1, 0, 1, 0, 0, 0, 0, 1, 0b101),
    "lw":   (0, 1, 1, 1, 1, 0, 0, 0, 0, 0b000),
    "sw":   (0, 1, 0, 0, 0, 1, 0, 0, 0, 0b000),
    "beq":  (0, 0, 0, 0, 0, 0, 1, 0, 0, 0b001),
    "j":    (0, 0, 0, 0, 0, 0, 0, 1, 0, 0b000),
}


def ctrl_bits(mnem):
    """Bus de 12 bits como cadena binaria."""
    key = "R" if mnem in FUNCTS else mnem
    t = CTRL[key]
    return "".join(str(b) for b in t[:9]) + format(t[9], "03b")


def reg(tok):
    tok = tok.strip().lstrip("$")
    if tok.isdigit():
        return int(tok)
    return REG_NAMES[tok]


def s32(v):
    v &= M32
    return v - (1 << 32) if v & 0x80000000 else v


def assemble(line, pc=0, labels=None):
    """Devuelve (palabra de 32 bits, mnemonico)."""
    labels = labels or {}
    text = line.split("#")[0].strip()
    mnem, _, rest = text.partition(" ")
    mnem = mnem.lower()
    ops = [o.strip() for o in rest.split(",")] if rest.strip() else []
    if mnem in FUNCTS:
        rd, rs, rt = reg(ops[0]), reg(ops[1]), reg(ops[2])
        return (rs << 21) | (rt << 16) | (rd << 11) | FUNCTS[mnem], mnem
    op = OPCODES[mnem]
    if mnem in ("addi", "slti", "andi", "ori"):
        rt, rs, imm = reg(ops[0]), reg(ops[1]), int(ops[2], 0)
        return (op << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF), mnem
    if mnem in ("lw", "sw"):
        rt = reg(ops[0])
        off, _, base = ops[1].partition("(")
        base = reg(base.rstrip(")"))
        return (op << 26) | (base << 21) | (rt << 16) | (int(off, 0) & 0xFFFF), mnem
    if mnem == "beq":
        rs, rt = reg(ops[0]), reg(ops[1])
        if ops[2] in labels:
            off = (labels[ops[2]] - (pc + 4)) >> 2
        else:
            off = int(ops[2], 0)
        return (op << 26) | (rs << 21) | (rt << 16) | (off & 0xFFFF), mnem
    if mnem == "j":
        idx = (labels[ops[0]] >> 2) if ops[0] in labels else int(ops[0], 0)
        return (op << 26) | (idx & 0x3FFFFFF), mnem
    raise ValueError(f"instruccion no soportada: {line}")


def assemble_program(lines, base=0):
    """Ensambla con etiquetas ('etq:' al inicio de la linea). Devuelve lista de (pc, word, texto)."""
    labels, items, pc = {}, [], base
    for raw in lines:
        t = raw.split("#")[0].strip()
        if not t:
            continue
        while ":" in t:
            lab, _, t = t.partition(":")
            labels[lab.strip()] = pc
            t = t.strip()
        if t:
            items.append((pc, t, raw.strip()))
            pc += 4
    return [(pc, assemble(t, pc, labels)[0], t) for pc, t, _ in items]


class CPU:
    """Modelo funcional de referencia (un paso = un ciclo de reloj)."""

    def __init__(self):
        self.regs = [0] * 32
        self.imem = {}   # indice -> palabra
        self.dmem = {}   # indice -> palabra
        self.pc = 0

    def load_program(self, prog):
        for pc, word, _ in prog:
            self.imem[(pc >> 2) & 0xFF] = word

    def step(self):
        ins = self.imem.get((self.pc >> 2) & 0xFF, 0)
        op, rs, rt, rd = ins >> 26, (ins >> 21) & 31, (ins >> 16) & 31, (ins >> 11) & 31
        funct, imm = ins & 63, ins & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        a, b = self.regs[rs] if rs else 0, self.regs[rt] if rt else 0
        nxt = (self.pc + 4) & M32
        wr = None
        if op == 0:
            res = {0b100000: (a + b) & M32, 0b100010: (a - b) & M32, 0b100100: a & b,
                   0b100101: a | b, 0b101010: int(s32(a) < s32(b))}.get(funct, 0)
            wr = (rd, res)
        elif op == 0b001000: wr = (rt, (a + simm) & M32)
        elif op == 0b001010: wr = (rt, int(s32(a) < simm))
        elif op == 0b001100: wr = (rt, a & imm)
        elif op == 0b001101: wr = (rt, a | imm)
        elif op == 0b100011:
            wr = (rt, self.dmem.get((((a + simm) & M32) >> 2) & 0xFF, 0))
        elif op == 0b101011:
            self.dmem[(((a + simm) & M32) >> 2) & 0xFF] = b
        elif op == 0b000100:
            if a == b:
                nxt = (self.pc + 4 + 4 * simm) & M32
        elif op == 0b000010:
            nxt = ((self.pc + 4) & 0xF0000000) | ((ins & 0x3FFFFFF) << 2)
        if wr and wr[0] != 0:
            self.regs[wr[0]] = wr[1] & M32
        self.pc = nxt
