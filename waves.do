add wave /tb_program/clk
add wave -radix hex /tb_program/w_pc /tb_program/w_instr
add wave -radix binary /tb_program/w_ctrl /tb_program/w_aluctl
add wave -radix hex /tb_program/w_alu
add wave /tb_program/w_zero
add wave -radix hex /tb_program/w_t0 /tb_program/w_t1 /tb_program/w_t2 /tb_program/w_t3 /tb_program/w_s4
run -all
wave zoom full
