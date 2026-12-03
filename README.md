# Datapath monociclo MIPS de 32 bits — Proyecto final de Arquitectura de Computadoras (2026B)

Implementación en Verilog del datapath monociclo MIPS con las 13 instrucciones obligatorias
(`add, sub, slt, or, and, addi, slti, andi, ori, sw, lw, beq, j`), testbenches con comprobación
automática y un reporte técnico web en `docs/index.html`.

**Integrantes:** _[COMPLETAR]_  
**Repositorio:** https://github.com/DanielRB-2005/Proyecto_Arquitectura  
**Reporte web:** https://danielrb-2005.github.io/Proyecto_Arquitectura/ _[COMPLETAR: agregar enlace de Vercel cuando esté desplegado]_

## Herramientas y dependencias

| Herramienta | Uso | Versión usada |
|---|---|---|
| ModelSim Intel FPGA Edition | compilar, simular y ver formas de onda (Windows, `run_modelsim.bat`) | 2020.1 (vlog 2020.02) |
| Icarus Verilog + GTKWave | alternativa para Linux/macOS (`make test`) | _[COMPLETAR si se usa: `iverilog -V`]_ |
| Python 3 (solo biblioteca estándar) | generar pruebas y reporte | _[COMPLETAR: `python3 --version`]_ |
| Git / GitHub | control de versiones y repositorio | GitHub (web) |
| Vercel | publicación del reporte web (carpeta `docs/`, ver `vercel.json`) | — |
| Figma | diseño de la página web | _[COMPLETAR: enlace al diseño]_ |

Instalación de la alternativa en Ubuntu/Debian: `sudo apt install iverilog gtkwave`.

## Cómo reproducir las simulaciones

Desde la raíz del repositorio:

```bash
make test      # compila y ejecuta tb_cases (22 casos) y tb_program (programa completo)
make report    # regenera docs/index.html incluyendo los resultados observados
make waves     # abre GTKWave con build/program.vcd
```

En Windows con ModelSim: doble clic en `run_modelsim.bat` (compila, corre `tb_cases` y `tb_program`,
regenera el reporte y ofrece abrir las ondas con `waves.do`). Si `vsim` no está en el PATH, ajusten la
línea `set PATH` dentro del `.bat`.

Sin `make`:

```bash
mkdir -p build
iverilog -g2005 -o build/cases.vvp   src/*.v tb/tb_cases.v   && vvp build/cases.vvp   | tee build/cases.log
iverilog -g2005 -o build/program.vvp src/*.v tb/tb_program.v  && vvp build/program.vvp | tee build/program.log
python3 tools/build_report.py
```

La salida termina con `RESULTADO: TODAS LAS PRUEBAS PASARON` cuando todo coincide. Los archivos
`build/cases.vcd` y `build/program.vcd` contienen las formas de onda. Para regenerar los vectores de
prueba: `python3 tools/gen_tests.py`.

## Estructura

```
src/    módulos Verilog (alu, alu_control, control_unit, regfile, pc_reg, imem, dmem, ext, mux2, mips_single)
tb/     tb_cases.v (una instrucción por caso) y tb_program.v (programa completo R, I y J)
tests/  cases.vh, prog.hex, regs_init.hex, dmem_init.hex, prog_expected.vh (generados por tools/gen_tests.py)
tools/  mips.py (ensamblador + modelo de referencia), gen_tests.py, build_report.py
docs/   index.html (reporte web) y cases.json
```

## Diseño en breve

- PC de 32 bits, dirección de byte alineada a 4; siguiente PC = `PC+4`, `PC+4+4·imm` (beq tomado) o
  `{PC+4[31:28], índice, 00}` (j, sin ranura de retardo).
- Memorias de 256 palabras de 32 bits indexadas por `addr[9:2]`.
- `$zero` siempre vale 0 y descarta escrituras. addi/slti/lw/sw/beq extienden con signo; andi/ori con ceros.
- Bus de controles de 12 bits: `{RegDst, ALUSrc, MemtoReg, RegWrite, MemRead, MemWrite, Branch, Jump, ExtOp, ALUOp[2:0]}`.

## Casos de prueba

Cada caso parte de un estado inicial documentado (`tests/cases.vh`), aplica una instrucción, da un
ciclo y compara controles, registros, memoria y PC. Incluye: las 13 instrucciones, beq tomado / no
tomado / hacia atrás, slt y slti verdadero y falso, inmediato negativo, andi/ori con bit 15 = 1,
sw/lw con desplazamiento negativo, j con bits altos de PC+4 y escrituras a `$zero`. La tabla completa
(código máquina, estado inicial, controles, esperado y observado) está en el reporte web.

Los valores esperados se escribieron a mano en `tools/gen_tests.py` y se verifican contra un modelo
de referencia independiente en Python antes de generar los archivos.

## Estado de validación

Simulado en ModelSim Intel FPGA Edition 2020.1 (24/nov/2026): compilación con 0 errores y 0 warnings;
`tb_cases`: 22/22 casos PASS; `tb_program`: 34/34 comprobaciones OK (PC final 0x50). Los logs están en
`build/` y alimentan la columna «Observado» del reporte (`python3 tools/build_report.py`).

## Flujo de trabajo con Git

Cada integrante trabaja en su propia rama y sube commits con su nombre (así quedan las contribuciones
identificables):

```bash
git clone <URL-del-repo> && cd <repo>
git checkout -b mi-nombre/tarea
# ... cambios ...
git add -A && git commit -m "Describe lo que hiciste"
git push -u origin mi-nombre/tarea     # y abrir Pull Request para que otro integrante revise
```

## Publicación en Vercel

Importar el repositorio en Vercel; `vercel.json` ya indica que no hay build y que el sitio estático
sale de `docs/`. Cada `git push` a `main` vuelve a publicar. Pongan el enlace final arriba, en «Reporte web».

## Uso de IA

Ver la declaración en el reporte web (sección «Declaración de uso de IA»). Cada integrante debe poder
explicar el funcionamiento general y una prueba propia en la defensa.
