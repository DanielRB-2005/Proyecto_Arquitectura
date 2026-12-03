`timescale 1ns/1ps
// Testbench por instruccion: cada caso parte de un estado inicial documentado,
// aplica UNA instruccion codificada, da un ciclo de reloj y compara contra lo esperado.
// Los casos estan en tests/cases.vh (generado por tools/gen_tests.py).
// Ejecutar desde la raiz del proyecto:  make test
module tb_cases;
    reg clk = 1'b0;
    reg rst = 1'b0;

    mips_single dut (.clk(clk), .rst(rst));

    integer pass_cnt = 0;
    integer fail_cnt = 0;
    integer case_fail;
    integer cid;
    reg [8*40-1:0] cname;
    reg [31:0]     cur_pc, cur_instr;
    reg [11:0]     exp_ctrl;

    initial begin
        $dumpfile("build/cases.vcd");
        $dumpvars(0, tb_cases);
    end

    // Estado inicial: registros y memorias en cero
    task clear_state;
        integer k;
        begin
            for (k = 0; k < 32;  k = k + 1) dut.u_rf.regs[k]  = 32'd0;
            for (k = 0; k < 256; k = k + 1) dut.u_dmem.mem[k] = 32'd0;
            for (k = 0; k < 256; k = k + 1) dut.u_imem.mem[k] = 32'd0;
        end
    endtask

    task begin_case;
        input integer      id;
        input [8*40-1:0]   name;
        input [31:0]       pc0;
        input [31:0]       instr;
        input [11:0]       ectrl;
        begin
            clear_state;
            cid = id; cname = name; cur_pc = pc0; cur_instr = instr;
            exp_ctrl = ectrl; case_fail = 0;
            dut.u_pc.pc = pc0;
            dut.u_imem.mem[pc0[9:2]] = instr;
        end
    endtask

    task set_reg;
        input [4:0]  r;
        input [31:0] v;
        begin dut.u_rf.regs[r] = v; end
    endtask

    task set_mem;
        input [31:0] byte_addr;
        input [31:0] v;
        begin dut.u_dmem.mem[byte_addr[9:2]] = v; end
    endtask

    // Comprueba controles antes del flanco y luego da un ciclo de reloj
    task run_case;
        begin
            #1;
            if (dut.ctrl_bus === exp_ctrl)
                $display("CTL|%0d|%b|%b|OK", cid, exp_ctrl, dut.ctrl_bus);
            else begin
                $display("CTL|%0d|%b|%b|FAIL", cid, exp_ctrl, dut.ctrl_bus);
                case_fail = case_fail + 1;
            end
            #4 clk = 1'b1;
            #5 clk = 1'b0;
            #1;
        end
    endtask

    task check_reg;
        input [4:0]  r;
        input [31:0] expv;
        reg   [31:0] got;
        begin
            got = dut.u_rf.regs[r];
            if (got === expv) $display("CHK|%0d|reg|%0d|%h|%h|OK", cid, r, expv, got);
            else begin
                $display("CHK|%0d|reg|%0d|%h|%h|FAIL", cid, r, expv, got);
                case_fail = case_fail + 1;
            end
        end
    endtask

    task check_mem;
        input [31:0] byte_addr;
        input [31:0] expv;
        reg   [31:0] got;
        begin
            got = dut.u_dmem.mem[byte_addr[9:2]];
            if (got === expv) $display("CHK|%0d|mem|%0d|%h|%h|OK", cid, byte_addr, expv, got);
            else begin
                $display("CHK|%0d|mem|%0d|%h|%h|FAIL", cid, byte_addr, expv, got);
                case_fail = case_fail + 1;
            end
        end
    endtask

    task check_pc;
        input [31:0] expv;
        reg   [31:0] got;
        begin
            got = dut.u_pc.pc;
            if (got === expv) $display("CHK|%0d|pc|0|%h|%h|OK", cid, expv, got);
            else begin
                $display("CHK|%0d|pc|0|%h|%h|FAIL", cid, expv, got);
                case_fail = case_fail + 1;
            end
        end
    endtask

    task end_case;
        begin
            if (case_fail == 0) begin
                pass_cnt = pass_cnt + 1;
                $display("CASE|%0d|%0s|%h|%h|PASS", cid, cname, cur_instr, cur_pc);
            end else begin
                fail_cnt = fail_cnt + 1;
                $display("CASE|%0d|%0s|%h|%h|FAIL", cid, cname, cur_instr, cur_pc);
            end
        end
    endtask

    initial begin
        #1;
`include "tests/cases.vh"
        $display("SUMMARY|%0d|%0d", pass_cnt, fail_cnt);
        if (fail_cnt == 0) $display("RESULTADO: TODAS LAS PRUEBAS PASARON (%0d casos)", pass_cnt);
        else               $display("RESULTADO: %0d CASO(S) FALLARON", fail_cnt);
        $finish;
    end
endmodule
