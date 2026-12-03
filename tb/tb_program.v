`timescale 1ns/1ps
// Testbench de programa completo: carga tests/prog.hex, tests/regs_init.hex y
// tests/dmem_init.hex, ejecuta 24 ciclos y compara el estado final.
// Recorre formatos R, I y J (ver formas de onda en build/program.vcd).
module tb_program;
    reg clk = 1'b0;
    reg rst = 1'b0;

    mips_single dut (.clk(clk), .rst(rst));

    // Senales de apoyo para las formas de onda
    wire [31:0] w_pc    = dut.pc_cur;
    wire [31:0] w_instr = dut.instr;
    wire [11:0] w_ctrl  = dut.ctrl_bus;
    wire [3:0]  w_aluctl = dut.alu_ctl;
    wire [31:0] w_alu   = dut.alu_y;
    wire        w_zero  = dut.zero;
    wire [31:0] w_t0 = dut.u_rf.regs[8];
    wire [31:0] w_t1 = dut.u_rf.regs[9];
    wire [31:0] w_t2 = dut.u_rf.regs[10];
    wire [31:0] w_t3 = dut.u_rf.regs[11];
    wire [31:0] w_s4 = dut.u_rf.regs[20];

    integer pass_cnt = 0;
    integer fail_cnt = 0;
    integer cid = 0;
    integer i;

    initial begin
        $dumpfile("build/program.vcd");
        $dumpvars(0, tb_program);
    end

    task check_reg;
        input [4:0]  r;
        input [31:0] expv;
        reg   [31:0] got;
        begin
            got = dut.u_rf.regs[r];
            if (got === expv) begin pass_cnt = pass_cnt + 1; $display("PRG|reg|%0d|%h|%h|OK", r, expv, got); end
            else begin fail_cnt = fail_cnt + 1; $display("PRG|reg|%0d|%h|%h|FAIL", r, expv, got); end
        end
    endtask

    task check_mem;
        input [31:0] byte_addr;
        input [31:0] expv;
        reg   [31:0] got;
        begin
            got = dut.u_dmem.mem[byte_addr[9:2]];
            if (got === expv) begin pass_cnt = pass_cnt + 1; $display("PRG|mem|%0d|%h|%h|OK", byte_addr, expv, got); end
            else begin fail_cnt = fail_cnt + 1; $display("PRG|mem|%0d|%h|%h|FAIL", byte_addr, expv, got); end
        end
    endtask

    task check_pc;
        input [31:0] expv;
        reg   [31:0] got;
        begin
            got = dut.u_pc.pc;
            if (got === expv) begin pass_cnt = pass_cnt + 1; $display("PRG|pc|0|%h|%h|OK", expv, got); end
            else begin fail_cnt = fail_cnt + 1; $display("PRG|pc|0|%h|%h|FAIL", expv, got); end
        end
    endtask

    initial begin
        #1;  // evita carrera con los initial de los modulos
        $readmemh("tests/prog.hex",      dut.u_imem.mem);
        $readmemh("tests/regs_init.hex", dut.u_rf.regs);
        $readmemh("tests/dmem_init.hex", dut.u_dmem.mem);
        #1;
        for (i = 0; i < 24; i = i + 1) begin
            #4 clk = 1'b1;
            #5 clk = 1'b0;
            #1;
        end
`include "tests/prog_expected.vh"
        $display("PRGSUMMARY|%0d|%0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) $display("RESULTADO: PROGRAMA COMPLETO CORRECTO (%0d comprobaciones)", pass_cnt);
        else               $display("RESULTADO: %0d COMPROBACION(ES) FALLARON", fail_cnt);
        $finish;
    end
endmodule
