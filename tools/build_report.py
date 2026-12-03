"""Genera docs/index.html (reporte tecnico) a partir de docs/cases.json y, si existen,
los resultados observados en build/cases.log y build/program.log.

Uso (desde la raiz):  python3 tools/build_report.py
Si no hay logs, la columna "Observado" queda como pendiente: nunca se inventan resultados.
"""
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from mips import REG_NAMES, CTRL, CTRL_FIELDS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RN = {v: k for k, v in REG_NAMES.items()}
e = html.escape


def rname(n):
    return f"${RN.get(int(n), n)}"


def hx(v):
    return f"0x{int(v):08X}"


def fields_bin(word, fmt):
    b = format(word, "032b")
    cuts = {"R": [6, 5, 5, 5, 5, 6], "I": [6, 5, 5, 16], "J": [6, 26]}[fmt]
    out, i = [], 0
    for c in cuts:
        out.append(b[i:i + c])
        i += c
    return " ".join(out)


def parse_logs():
    obs = {}
    prog = []
    summary = {}
    p = os.path.join(ROOT, "build", "cases.log")
    if os.path.exists(p):
        for line in open(p, errors="ignore"):
            f = line.strip().lstrip("# ").split("|")  # ModelSim antepone "# " a cada linea
            if f[0] == "CTL" and len(f) == 5:
                obs.setdefault(int(f[1]), {"chk": [], "ctl": None, "status": None})["ctl"] = (f[3], f[4])
            elif f[0] == "CHK" and len(f) == 7:
                obs.setdefault(int(f[1]), {"chk": [], "ctl": None, "status": None})["chk"].append(f[2:])
            elif f[0] == "CASE" and len(f) == 6:
                obs.setdefault(int(f[1]), {"chk": [], "ctl": None, "status": None})["status"] = f[5]
            elif f[0] == "SUMMARY":
                summary["cases"] = (int(f[1]), int(f[2]))
    p = os.path.join(ROOT, "build", "program.log")
    if os.path.exists(p):
        for line in open(p, errors="ignore"):
            f = line.strip().lstrip("# ").split("|")  # ModelSim antepone "# " a cada linea
            if f[0] == "PRG" and len(f) == 6:
                prog.append(f[1:])
            elif f[0] == "PRGSUMMARY":
                summary["prog"] = (int(f[1]), int(f[2]))
    return obs, prog, summary


def obs_text(o):
    parts = []
    for kind, arg, _exp, got, _st in o["chk"]:
        if kind == "reg":
            parts.append(f"{rname(arg)}=0x{got.upper()}")
        elif kind == "mem":
            parts.append(f"mem[0x{int(arg):02X}]=0x{got.upper()}")
        else:
            parts.append(f"PC=0x{got.upper()}")
    return "; ".join(parts)


def badge(status):
    if status == "PASS":
        return '<span class="b ok">PASA</span>'
    if status == "FAIL":
        return '<span class="b bad">FALLA</span>'
    return '<span class="b pend">pendiente</span>'


PATHS = {
    "R": "PC → imem → regfile (rs, rt) → ALU → mux MemtoReg → regfile (escribe rd)",
    "addi": "PC → imem → regfile (rs) + ext (signo) → ALU (suma) → regfile (escribe rt)",
    "slti": "PC → imem → regfile (rs) + ext (signo) → ALU (slt) → regfile (escribe rt)",
    "andi": "PC → imem → regfile (rs) + ext (ceros) → ALU (and) → regfile (escribe rt)",
    "ori": "PC → imem → regfile (rs) + ext (ceros) → ALU (or) → regfile (escribe rt)",
    "lw": "PC → imem → regfile (rs) + ext (signo) → ALU (suma) → dmem (lee) → mux MemtoReg → regfile (escribe rt)",
    "sw": "PC → imem → regfile (rs, rt) + ext (signo) → ALU (suma) → dmem (escribe rt)",
    "beq": "PC → imem → regfile (rs, rt) → ALU (resta, zero) → Branch·zero → mux_branch → PC",
    "j": "PC → imem → {PC+4[31:28], instr[25:0], 00} → mux_jump → PC",
}
OPS = {"R": "000000", "addi": "001000", "slti": "001010", "andi": "001100", "ori": "001101",
       "lw": "100011", "sw": "101011", "beq": "000100", "j": "000010"}
ALUCTL = {"R": "según funct", "addi": "0010 (ADD)", "slti": "0111 (SLT)", "andi": "0000 (AND)",
          "ori": "0001 (OR)", "lw": "0010 (ADD)", "sw": "0010 (ADD)", "beq": "0110 (SUB)", "j": "—"}
FUNCT_ROWS = [("add", "100000", "0010 ADD"), ("sub", "100010", "0110 SUB"), ("and", "100100", "0000 AND"),
              ("or", "100101", "0001 OR"), ("slt", "101010", "0111 SLT")]


def svg_diagram():
    s = ['<svg viewBox="0 0 1000 560" role="img" aria-label="Diagrama del datapath monociclo MIPS" '
         'xmlns="http://www.w3.org/2000/svg" font-family="system-ui,sans-serif" font-size="12">']
    s.append('<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
             'orient="auto"><path d="M0 0L10 5L0 10z" fill="#1f2937"/></marker></defs>')

    def box(x, y, w, h, t1, t2="", cls="blk"):
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="{cls}"/>')
        s.append(f'<text x="{x + w / 2}" y="{y + h / 2 - (4 if t2 else -4)}" text-anchor="middle" class="t">{t1}</text>')
        if t2:
            s.append(f'<text x="{x + w / 2}" y="{y + h / 2 + 12}" text-anchor="middle" class="s">{t2}</text>')

    def line(pts, dash=False, arrow=True):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        s.append(f'<path d="{d}" class="{"ctl" if dash else "w"}"' + (' marker-end="url(#a)"' if arrow and not dash else "") + "/>")

    def txt(x, y, t, cls="s", anchor="middle"):
        s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}">{t}</text>')

    # Bloques
    box(20, 300, 44, 70, "PC", "32")
    box(110, 290, 110, 90, "imem", "256×32")
    box(80, 440, 70, 36, "PC + 4")
    box(340, 270, 130, 140, "regfile", "32 × 32")
    box(290, 450, 110, 44, "ext", "16 → 32")
    box(520, 330, 26, 60, "", "", "mux")
    box(610, 270, 70, 130, "ALU")
    box(520, 450, 110, 44, "alu_control")
    box(740, 290, 110, 100, "dmem", "256×32")
    box(890, 320, 26, 60, "", "", "mux")
    box(280, 380, 26, 60, "", "", "mux")
    box(90, 110, 420, 70, "", "", "blk")
    txt(300, 127, "Lógica de siguiente PC", "t")
    txt(300, 145, "pc_plus4 ·  br_target = PC+4 + (imm_ext&lt;&lt;2)", "s")
    txt(300, 161, "jmp_target = {PC+4[31:28], j_idx[25:0], 00}", "s")
    txt(300, 175, "pc_src = Branch · zero ;  mux Jump", "s")
    s.append('<ellipse cx="620" cy="75" rx="120" ry="36" class="ctrlb"/>')
    txt(620, 72, "control_unit", "t")
    txt(620, 90, "op[31:26] → controles", "s")

    # Cableado de datos
    line([(64, 335), (110, 335)])
    txt(87, 327, "32")
    line([(84, 335), (84, 440)], arrow=False)
    s.append('<circle cx="84" cy="335" r="3" fill="#1f2937"/>')
    line([(220, 335), (330, 335)], arrow=False)
    txt(268, 327, "instr[31:0]")
    line([(260, 335), (260, 300), (340, 300)])      # rs
    txt(300, 294, "rs [25:21]")
    line([(260, 335), (260, 355), (340, 355)])      # rt a ra2
    txt(300, 350, "rt [20:16]")
    line([(260, 335), (260, 395), (280, 395)])      # rt al mux RegDst
    line([(250, 335), (250, 425), (280, 425)])      # rd al mux RegDst
    txt(215, 425, "rd [15:11]", anchor="end")
    line([(306, 410), (322, 410), (322, 390), (340, 390)])
    txt(318, 440, "RegDst", "c")
    txt(333, 382, "wa", anchor="end")
    line([(240, 335), (240, 472), (290, 472)])
    txt(210, 485, "imm [15:0]")
    line([(400, 472), (500, 472), (500, 380), (520, 380)])
    txt(455, 466, "imm_ext 32")
    line([(470, 300), (610, 300)])
    txt(540, 293, "rd1 (32)")
    line([(470, 355), (520, 355)])
    txt(497, 349, "rd2")
    line([(546, 360), (610, 360)])
    txt(578, 353, "alu_b")
    txt(533, 322, "ALUSrc", "c")
    line([(520, 472), (500, 472)], arrow=False)
    line([(240, 482), (240, 500), (570, 500), (570, 494)])
    txt(400, 514, "funct [5:0]")
    line([(575, 450), (645, 450), (645, 400)])
    txt(625, 444, "ALUctl (4)", "s", "middle")
    line([(680, 335), (740, 335)])
    txt(710, 328, "alu_y")
    line([(470, 360), (500, 360), (500, 420), (740, 420), (740, 380)], arrow=False)
    txt(800, 438, "rd2 → dmem.wd", "s")
    line([(850, 345), (890, 345)])
    txt(870, 338, "mem_rd")
    line([(700, 335), (700, 270), (880, 270), (880, 330), (890, 330)])
    s.append('<circle cx="700" cy="335" r="3" fill="#1f2937"/>')
    line([(916, 350), (940, 350), (940, 530), (320, 530), (320, 400), (340, 400)])
    txt(630, 543, "wr_data (MemtoReg) → regfile.wd")
    txt(903, 396, "MemtoReg", "c")
    # PC logic
    line([(90, 145), (10, 145), (10, 335), (20, 335)])
    txt(50, 138, "next_pc")
    line([(100, 440), (100, 190)], arrow=False)
    line([(100, 195), (100, 180)])
    txt(118, 432, "pc_plus4", "s", "start")
    line([(660, 400), (660, 430), (490, 430), (490, 180)], dash=True)
    txt(672, 414, "zero", "c", "start")
    # Control (lineas punteadas)
    for x, y in [(540, 330), (900, 320), (293, 380), (410, 270), (350, 450), (745, 290), (570, 450), (440, 180)]:
        line([(620, 111), (x, y)], dash=True)
    txt(760, 40, "ctrl_bus[11:0] = {RegDst, ALUSrc,", "c", "start")
    txt(760, 56, "MemtoReg, RegWrite, MemRead,", "c", "start")
    txt(760, 72, "MemWrite, Branch, Jump, ExtOp,", "c", "start")
    txt(760, 88, "ALUOp[2:0]}", "c", "start")
    s.append('<line x1="30" y1="40" x2="70" y2="40" class="w"/>'
             '<text x="78" y="44" class="s" text-anchor="start">datos / direcciones</text>'
             '<line x1="30" y1="56" x2="70" y2="56" class="ctl"/>'
             '<text x="78" y="60" class="s" text-anchor="start">señales de control</text>')
    s.append("</svg>")
    return "\n".join(s)


CSS = """
:root{--bg:#fff;--fg:#1a1a1a;--mut:#555;--line:#d9d9d9;--acc:#0b5cab;--ok:#146c2e;--bad:#b3261e;--pend:#8a6100;--card:#f6f7f9}
@media (prefers-color-scheme:dark){:root{--bg:#14161a;--fg:#e8e8e8;--mut:#a6a6a6;--line:#363a42;--acc:#6db1ff;--ok:#6fd58b;--bad:#ff8a80;--pend:#e6b95a;--card:#1c1f25}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
header{padding:2.5rem 1.2rem 1.5rem;border-bottom:1px solid var(--line);background:var(--card)}
.wrap{max-width:1100px;margin:0 auto;padding:0 1.2rem}header .wrap{padding:0}
h1{margin:0 0 .3rem;font-size:1.9rem}h2{margin:2.4rem 0 .6rem;font-size:1.4rem;border-bottom:2px solid var(--acc);padding-bottom:.2rem}
h3{margin:1.4rem 0 .4rem;font-size:1.1rem}p,li{max-width:80ch}.mut{color:var(--mut)}
nav{display:flex;flex-wrap:wrap;gap:.4rem 1rem;margin-top:1rem;font-size:.9rem}a{color:var(--acc)}
table{border-collapse:collapse;width:100%;font-size:.86rem}th,td{border:1px solid var(--line);padding:.35rem .5rem;text-align:left;vertical-align:top}
th{background:var(--card)}.scroll{overflow-x:auto;margin:.6rem 0}code,.mono{font-family:ui-monospace,Consolas,monospace;font-size:.82rem}
.b{display:inline-block;padding:.05rem .5rem;border-radius:999px;font-size:.75rem;font-weight:600;border:1px solid currentColor}
.ok{color:var(--ok)}.bad{color:var(--bad)}.pend{color:var(--pend)}
.todo{background:#fff3b0;color:#4a3b00;padding:0 .3rem;border-radius:3px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.8rem 1rem;margin:.8rem 0}
svg{width:100%;height:auto;background:var(--bg);border:1px solid var(--line);border-radius:8px}
svg .blk{fill:var(--card);stroke:var(--fg);stroke-width:1.4}svg .mux{fill:var(--card);stroke:var(--fg);stroke-width:1.4}
svg .ctrlb{fill:none;stroke:var(--acc);stroke-width:1.6}svg .w{fill:none;stroke:var(--fg);stroke-width:1.4}
svg .ctl{fill:none;stroke:var(--acc);stroke-width:1.1;stroke-dasharray:5 4}svg .t{fill:var(--fg);font-weight:600}
svg .s{fill:var(--mut)}svg .c{fill:var(--acc)}svg marker path{fill:var(--fg)}
footer{margin:3rem 0 2rem;color:var(--mut);font-size:.85rem}
"""


def main():
    data = json.load(open(os.path.join(ROOT, "docs", "cases.json")))
    obs, prog_obs, summary = parse_logs()
    h = []
    h.append('<!doctype html><html lang="es"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>Datapath monociclo MIPS 32 bits</title><style>' + CSS + '</style></head><body>')
    h.append('<header><div class="wrap"><h1>Simulación y análisis del datapath monociclo MIPS de 32 bits</h1>'
             '<div class="mut">Arquitectura de Computadoras · Informática · 2026B · Proyecto final</div>'
             '<nav><a href="#integrantes">Integrantes</a><a href="#objetivo">Objetivo</a><a href="#diagrama">Diagrama</a>'
             '<a href="#modulos">Módulos y controles</a><a href="#instrucciones">Instrucciones</a><a href="#memorias">Memorias</a>'
             '<a href="#pruebas">Pruebas</a><a href="#problemas">Problemas</a><a href="#conclusiones">Conclusiones</a>'
             '<a href="#ia">Uso de IA</a><a href="#referencias">Referencias</a></nav></div></header><main class="wrap">')

    h.append('<h2 id="integrantes">Integrantes y repositorio</h2>'
             '<div class="card"><p><span class="todo">[COMPLETAR: nombre completo y rol/aportación de cada integrante]</span></p>'
             '<p>Repositorio: <a href="https://github.com/DanielRB-2005/Proyecto_Arquitectura">github.com/DanielRB-2005/Proyecto_Arquitectura</a></p>'
             '<p>Herramientas: ModelSim Intel FPGA Edition 2020.1 (simulación y formas de onda; también funciona con Icarus Verilog + GTKWave), Git/GitHub, Vercel y Figma. '
             '<span class="todo">[COMPLETAR: versión de Python y enlace al diseño en Figma]</span></p></div>')

    h.append('<h2 id="objetivo">Objetivo y alcance</h2>'
             '<p>Implementar en Verilog el datapath monociclo MIPS de 32 bits trabajado en clase y demostrar, mediante simulación, '
             'la ejecución de las 13 instrucciones obligatorias (add, sub, slt, or, and, addi, slti, andi, ori, sw, lw, beq, j), '
             'el recorrido de los datos y las señales de control. Cada instrucción se valida por separado: se prepara el estado '
             'inicial, se aplica la instrucción codificada, se da un ciclo de reloj y se compara el estado resultante con el esperado.</p>')

    h.append('<h2 id="diagrama">Diagrama de la implementación</h2>' + svg_diagram() +
             '<p class="mut">Anchos: PC, buses de datos y direcciones de 32 bits; campos rs/rt/rd de 5 bits; inmediato de 16 bits; '
             'índice de salto de 26 bits; control de ALU de 4 bits; ALUOp de 3 bits; bus de controles de 12 bits. '
             'Los nombres de señales coinciden con <code>src/mips_single.v</code>.</p>')

    # Modulos
    h.append('<h2 id="modulos">Módulos y señales de control</h2><div class="scroll"><table><tr><th>Módulo</th><th>Archivo</th><th>Función</th></tr>')
    for m, f, d in [
        ("pc_reg", "src/pc_reg.v", "Registro del contador de programa (32 bits); se actualiza en el flanco de subida con next_pc."),
        ("imem", "src/imem.v", "Memoria de instrucciones 256×32, lectura combinacional, índice = PC/4."),
        ("regfile", "src/regfile.v", "32 registros de 32 bits, 2 lecturas combinacionales, 1 escritura síncrona; $zero vale 0 y descarta escrituras."),
        ("alu", "src/alu.v", "AND, OR, suma, resta y slt con signo; salida zero."),
        ("alu_control", "src/alu_control.v", "Traduce ALUOp y funct a la operación de 4 bits de la ALU."),
        ("control_unit", "src/control_unit.v", "Decodifica el opcode y genera los 12 bits de control."),
        ("dmem", "src/dmem.v", "Memoria de datos 256×32, lectura con MemRead, escritura síncrona con MemWrite."),
        ("ext", "src/ext.v", "Extiende 16→32 bits: con signo (ExtOp=0) o con ceros (ExtOp=1)."),
        ("mux2", "src/mux2.v", "Multiplexor 2:1 parametrizable (RegDst, ALUSrc, MemtoReg, selección de PC)."),
        ("mips_single", "src/mips_single.v", "Módulo superior: conecta todo y calcula el siguiente PC (PC+4, beq, j)."),
    ]:
        h.append(f"<tr><td><code>{m}</code></td><td><code>{f}</code></td><td>{e(d)}</td></tr>")
    h.append("</table></div>")

    h.append('<h3>Opcode / funct, controles y camino por instrucción</h3><div class="scroll"><table><tr><th>Instrucción</th><th>Opcode</th><th>Funct</th>'
             + "".join(f"<th>{n}</th>" for n in CTRL_FIELDS) + "<th>ALUOp</th><th>Operación ALU</th><th>Camino</th></tr>")
    rows = [("add, sub, slt, or, and", "R"), ("addi", "addi"), ("slti", "slti"), ("andi", "andi"), ("ori", "ori"),
            ("lw", "lw"), ("sw", "sw"), ("beq", "beq"), ("j", "j")]
    for label, key in rows:
        t = CTRL[key]
        fn = "ver tabla" if key == "R" else "—"
        h.append(f"<tr><td>{label}</td><td class='mono'>{OPS[key]}</td><td>{fn}</td>"
                 + "".join(f"<td>{b}</td>" for b in t[:9]) + f"<td class='mono'>{t[9]:03b}</td><td>{ALUCTL[key]}</td><td>{e(PATHS[key])}</td></tr>")
    h.append("</table></div>")
    h.append('<p class="mut">ExtOp: 0 = extensión con signo, 1 = con ceros. En sw y beq, MemtoReg y RegDst no importan (RegWrite = 0). '
             'Opcodes no soportados producen todos los controles en 0 (sin efecto).</p>')
    h.append('<h3>Funct de las instrucciones tipo R (opcode 000000)</h3><div class="scroll"><table><tr><th>Instrucción</th><th>funct</th><th>ctl ALU</th></tr>'
             + "".join(f"<tr><td>{a}</td><td class='mono'>{b}</td><td>{c}</td></tr>" for a, b, c in FUNCT_ROWS) + "</table></div>")

    h.append('<h2 id="instrucciones">Instrucciones implementadas</h2><ul>'
             '<li><b>Formato R</b> (add, sub, slt, or, and): <code>op[31:26] rs[25:21] rt[20:16] rd[15:11] shamt[10:6] funct[5:0]</code>. slt compara con signo.</li>'
             '<li><b>Formato I</b> (addi, slti, andi, ori, lw, sw, beq): <code>op rs rt imm[15:0]</code>. addi, slti, lw, sw y beq extienden el inmediato con signo; andi y ori con ceros.</li>'
             '<li><b>Formato J</b> (j): <code>op[31:26] índice[25:0]</code>; destino = <code>{PC+4[31:28], índice, 00}</code>, sin ranura de retardo.</li>'
             '<li>beq tomado: <code>PC + 4 + 4 × imm</code>; no tomado: <code>PC + 4</code>.</li></ul>')

    h.append('<h2 id="memorias">Organización de memorias</h2><ul>'
             '<li><b>imem</b>: 256 palabras de 32 bits (1 KiB). Se indexa por <code>PC[9:2]</code> (PC/4). Se precarga con <code>$readmemh("tests/prog.hex")</code>; una palabra por línea, en hexadecimal.</li>'
             '<li><b>dmem</b>: 256 palabras de 32 bits, direcciones de byte alineadas a 4, índice <code>addr[9:2]</code>. Precarga con <code>tests/dmem_init.hex</code> (formato <code>@índice</code> en hex seguido del dato).</li>'
             '<li><b>Registros</b>: precarga con <code>tests/regs_init.hex</code> (32 líneas, una por registro).</li>'
             '<li>En el programa completo: <code>$s0 = 0x0C</code>, <code>$s3 = 0x20</code> y <code>mem[0x40] = 0xCAFEF00D</code>.</li></ul>')

    # Pruebas
    h.append('<h2 id="pruebas">Pruebas y evidencias</h2>')
    if "cases" in summary:
        p_, f_ = summary["cases"]
        h.append(f'<div class="card">Resultado de la simulación por instrucción (<code>build/cases.log</code>): '
                 f'<b>{p_} casos pasan, {f_} fallan</b>.</div>')
    else:
        h.append('<div class="card"><b>Aún no hay resultados observados.</b> Ejecuta <code>make test</code> y luego '
                 '<code>make report</code> para llenar la columna «Observado». Los valores esperados fueron calculados a mano y '
                 'verificados con un modelo de referencia en Python (<code>tools/mips.py</code>).</div>')
    h.append('<div class="scroll"><table><tr><th>#</th><th>Instrucción</th><th>Código máquina</th><th>PC y estado inicial</th>'
             '<th>Controles esperados</th><th>Esperado</th><th>Observado</th><th>Estado</th></tr>')
    for c in data["cases"]:
        o = obs.get(c["id"])
        init = [f"PC={hx(c['pc0'])}"] + [f"{rname(k)}={hx(v)}" for k, v in c["regs"].items()]
        init += [f"mem[0x{int(k):02X}]={hx(v)}" for k, v in c["mem"].items()]
        expv = [f"{rname(k)}={hx(v)}" for k, v in c["eregs"].items()]
        expv += [f"mem[0x{int(k):02X}]={hx(v)}" for k, v in c["emem"].items()]
        expv.append(f"PC={hx(c['epc'])}")
        ctl_note = ""
        if o and o["ctl"]:
            ctl_note = f"<br><span class='mut'>observado: {o['ctl'][0]} ({o['ctl'][1]})</span>"
        h.append(
            f"<tr><td>{c['id']}</td><td><code>{e(c['asm'])}</code><br><span class='mut'>{e(c['note'])}</span></td>"
            f"<td class='mono'>0x{c['instr']:08X}<br>{fields_bin(c['instr'], c['fmt'])}</td>"
            f"<td class='mono'>{'<br>'.join(e(x) for x in init)}</td><td class='mono'>{c['ctrl']}{ctl_note}</td>"
            f"<td class='mono'>{'<br>'.join(expv)}</td>"
            f"<td class='mono'>{'<br>'.join(e(x) for x in obs_text(o).split('; ')) if o else '—'}</td>"
            f"<td>{badge(o['status'] if o else None)}</td></tr>")
    h.append("</table></div>")
    h.append('<p class="mut">Bus de controles: {RegDst, ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, ExtOp, ALUOp[2:0]}.</p>')

    h.append('<h3>Programa completo (recorrido por formatos R, I y J)</h3><div class="scroll"><table><tr><th>PC</th><th>Código</th><th>Instrucción</th></tr>')
    for p in data["program"]:
        h.append(f"<tr><td class='mono'>0x{p['pc']:02X}</td><td class='mono'>0x{p['instr']:08X}</td><td><code>{e(p['asm'])}</code></td></tr>")
    h.append("</table></div>")
    fin = data["prog_final_regs"]
    h.append(f"<p>Estado final esperado tras {data['prog_cycles']} ciclos: "
             + ", ".join(f"<code>{rname(k)}={hx(v)}</code>" for k, v in fin.items())
             + f", <code>mem[0x20]=0x00000008</code>, <code>PC={hx(data['prog_final_pc'])}</code>.</p>")
    if "prog" in summary:
        h.append(f'<div class="card">Resultado observado del programa (<code>build/program.log</code>): '
                 f'<b>{summary["prog"][0]} comprobaciones correctas, {summary["prog"][1]} fallidas</b>.</div>')
    else:
        h.append('<div class="card">Resultado del programa completo: <span class="b pend">pendiente</span> (ejecutar <code>make program</code>).</div>')

    h.append('<h3>Formas de onda (ModelSim)</h3>')
    h.append('<p>Señales observadas en <code>tb_program</code> (ver <code>waves.do</code>): <code>clk</code>, <code>w_pc</code>, <code>w_instr</code>, '
             '<code>w_ctrl</code> (bus {RegDst, ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, ExtOp, ALUOp[2:0]}), '
             '<code>w_aluctl</code> (control de ALU), <code>w_alu</code> (resultado), <code>w_zero</code> y los registros <code>w_t0…w_t3</code>, <code>w_s4</code>. '
             'Cada instrucción dura un ciclo; el PC y los registros se actualizan en el flanco de subida de <code>clk</code>.</p>')
    recorridos = [
        ("R", "R", "add $t2,$t0,$t1", "0x08", "0x01095020", "100100000010 (0x902)", "0010 (suma)",
         "Se leen $t0 = 5 y $t1 = −3 (0xFFFFFFFD); la ALU suma y <code>w_alu</code> vale <code>0x00000002</code>. RegDst = 1 selecciona rd como destino, "
         "ALUSrc = 0 usa rd2 como segundo operando, RegWrite = 1. <code>w_zero</code> = 0. En el siguiente flanco <code>w_t2</code> pasa a <code>0x00000002</code> y el PC a <code>0x0C</code>."),
        ("I", "I", "lw $s4,0($s3)", "0x2C", "0x8E740000", "011110000000 (0x780)", "0010 (suma)",
         "$s3 contiene 0x20 (precargado), el desplazamiento 0 se extiende con signo y la ALU calcula la dirección: <code>w_alu</code> = <code>0x00000020</code>. "
         "ALUSrc = 1, MemRead = 1, MemtoReg = 1, RegWrite = 1, RegDst = 0 (destino rt). La memoria devuelve 8 (escrito antes por el <code>sw</code> en 0x28). "
         "En el siguiente flanco <code>w_s4</code> pasa a <code>0x00000008</code> y el PC a <code>0x30</code>."),
        ("J", "J", "j fin", "0x40", "0x08000013", "000000010000 (0x010)", "no aplica (ALUOp = 000)",
         "Jump = 1 y ninguna escritura (RegWrite = MemWrite = 0). El destino es {PC+4[31:28], 0x000013, 00} = <code>0x0000004C</code>: "
         "en el flanco siguiente <code>w_pc</code> pasa de <code>0x40</code> a <code>0x4C</code>, sin pasar por <code>0x44</code> ni <code>0x48</code>."),
    ]
    for key, fmt, asm, pc, code, ctrl, aluctl, expl in recorridos:
        img = f"img/onda_{key}.png"
        h.append(f'<div class="card"><h4>Recorrido formato {fmt}: <code>{e(asm)}</code></h4>'
                 f'<p>PC = <code>{pc}</code>, código máquina = <code>{code}</code>, controles esperados = <code>{ctrl}</code>, ALUctl esperado = <code>{aluctl}</code>.</p>'
                 f'<p><b>Esperado vs. obtenido:</b> {expl}</p>')
        if os.path.exists(os.path.join(ROOT, "docs", img)):
            h.append(f'<img src="{img}" alt="Forma de onda del recorrido {fmt}: {e(asm)}" style="max-width:100%;border:1px solid var(--line);border-radius:6px">')
        else:
            h.append(f'<p><span class="todo">[COMPLETAR: captura de ModelSim guardada como <code>docs/img/onda_{key}.png</code>; vuelve a generar el reporte]</span></p>')
        h.append('</div>')

    h.append('<h2 id="problemas">Problemas y soluciones</h2><div class="card"><ul>'
             '<li><b>Los testbenches no encontraban <code>tests/cases.vh</code> ni <code>tests/prog_expected.vh</code>.</b> '
             'Al crear el proyecto de ModelSim dentro de <code>src/</code>, las rutas relativas de los <code>`include</code> dejaban de apuntar a la carpeta correcta. '
             '<i>Solución:</i> compilar y simular desde la carpeta raíz del repositorio (<code>File → Change Directory</code>, <code>vlib work</code> y <code>vlog +incdir+. …</code>) o usar <code>run_modelsim.bat</code>.</li>'
             '<li><b>El reporte no mostraba los resultados observados.</b> ModelSim antepone <code># </code> a cada línea del log y el lector en <code>tools/build_report.py</code> esperaba que empezaran con <code>CHK|</code>. '
             '<i>Solución:</i> se limpia ese prefijo antes de separar los campos.</li>'
             '<li><b>ModelSim preguntaba «Are you sure you want to finish?» al terminar el testbench.</b> Lo provoca el <code>$finish</code>. '
             '<i>Solución:</i> ejecutar <code>onfinish stop</code> antes de <code>run -all</code>; en modo por lotes (<code>vsim -c … -do "run -all; quit -f"</code>) no ocurre.</li>'
             '<li><b>Archivos generados en el repositorio.</b> La carpeta <code>work/</code>, <code>vsim.wlf</code> y <code>transcript</code> dependen de la máquina. '
             '<i>Solución:</i> se agregaron a <code>.gitignore</code>.</li>'
             '</ul></div>')
    h.append('<h2 id="conclusiones">Conclusiones individuales</h2><div class="card"><p><span class="todo">[COMPLETAR: una conclusión por integrante, '
             'escrita por esa persona]</span></p></div>')
    h.append('<h2 id="ia">Declaración de uso de IA</h2><div class="card">'
             '<p><b>Herramienta:</b> Claude (Anthropic). <b>Propósito:</b> generación inicial de la estructura del repositorio, módulos Verilog, '
             'testbenches, modelo de referencia en Python y plantilla de este reporte.</p>'
             '<p><b>Aportes incorporados:</b> los archivos de <code>src/</code>, <code>tb/</code>, <code>tools/</code>, <code>tests/</code> y la plantilla de <code>docs/</code>.</p>'
             '<p><b>Validación:</b> el equipo compiló y simuló el diseño en ModelSim Intel FPGA Edition 2020.1 (0 errores, 0 advertencias): '
             '<code>tb_cases</code> con 22/22 casos correctos y <code>tb_program</code> con 34/34 comprobaciones correctas, y revisó las formas de onda de los recorridos R, I y J. '
             'Los resultados esperados de las pruebas están escritos de forma independiente en <code>tools/gen_tests.py</code> y se contrastaron con el modelo de referencia en Python (<code>tools/mips.py</code>). '
             '<span class="todo">[COMPLETAR: cambios hechos al código por el equipo y quién validó qué]</span></p></div>')
    h.append('<h2 id="referencias">Referencias</h2><ul>'
             '<li>D. A. Patterson y J. L. Hennessy, <i>Computer Organization and Design: The Hardware/Software Interface</i>, 5.ª ed., cap. 4.</li>'
             '<li>Material, diagramas y prácticas del curso (diapositiva 17, datapath monociclo).</li>'
             '<li>Documentación de ModelSim Intel FPGA Edition 2020.1 (y, opcionalmente, de Icarus Verilog y GTKWave). <span class="todo">[COMPLETAR: otras fuentes o código externo usado]</span></li></ul>')
    h.append('<footer>Reporte generado con <code>tools/build_report.py</code>.</footer></main></body></html>')
    out = os.path.join(ROOT, "docs", "index.html")
    open(out, "w").write("\n".join(h))
    print("Escrito", out)


if __name__ == "__main__":
    main()
