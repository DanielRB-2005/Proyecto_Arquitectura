# Uso (desde la raiz del proyecto):
#   make test      compila y ejecuta ambos testbenches
#   make report    regenera docs/index.html con los resultados observados
#   make waves     abre GTKWave con el programa completo
SRC = src/alu.v src/alu_control.v src/control_unit.v src/regfile.v src/pc_reg.v \
      src/imem.v src/dmem.v src/mux2.v src/ext.v src/mips_single.v

.PHONY: all test cases program report waves tests-gen clean

all: test

tests-gen:
	python3 tools/gen_tests.py

build/cases.vvp: $(SRC) tb/tb_cases.v tests/cases.vh
	@mkdir -p build
	iverilog -g2005 -Wall -o $@ $(SRC) tb/tb_cases.v

build/program.vvp: $(SRC) tb/tb_program.v tests/prog_expected.vh
	@mkdir -p build
	iverilog -g2005 -Wall -o $@ $(SRC) tb/tb_program.v

cases: build/cases.vvp
	vvp build/cases.vvp | tee build/cases.log

program: build/program.vvp
	vvp build/program.vvp | tee build/program.log

test: cases program

report:
	python3 tools/build_report.py

waves: program
	gtkwave build/program.vcd &

clean:
	rm -rf build/*
