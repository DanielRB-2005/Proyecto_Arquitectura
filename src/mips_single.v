// Datapath monociclo MIPS de 32 bits (modulo superior).
// Instrucciones: add, sub, slt, or, and, addi, slti, andi, ori, sw, lw, beq, j.
module mips_single (
    input clk,
    input rst
);
    // ---------------- Senales ----------------
    wire [31:0] pc_cur, pc_plus4, pc_next, pc_branch_sel;
    wire [31:0] instr;
    wire [31:0] rd1, rd2, imm_ext, alu_b, alu_y, mem_rd, wr_data;
    wire [31:0] br_target, jmp_target;
    wire [4:0]  wr_addr;
    wire [3:0]  alu_ctl;
    wire        zero, pc_src;

    // Campos de la instruccion
    wire [5:0]  op     = instr[31:26];
    wire [4:0]  rs     = instr[25:21];
    wire [4:0]  rt     = instr[20:16];
    wire [4:0]  rdreg  = instr[15:11];
    wire [15:0] imm16  = instr[15:0];
    wire [5:0]  funct  = instr[5:0];
    wire [25:0] j_idx  = instr[25:0];

    // Controles
    wire       reg_dst, alu_src, mem_to_reg, reg_write, mem_read;
    wire       mem_write, branch, jump, ext_op;
    wire [2:0] alu_op;

    // Bus de controles (para observar en testbench y formas de onda)
    wire [11:0] ctrl_bus = {reg_dst, alu_src, mem_to_reg, reg_write, mem_read,
                            mem_write, branch, jump, ext_op, alu_op};

    // ---------------- Siguiente PC ----------------
    assign pc_plus4   = pc_cur + 32'd4;
    assign br_target  = pc_plus4 + {imm_ext[29:0], 2'b00};       // PC+4 + 4*imm
    assign jmp_target = {pc_plus4[31:28], j_idx, 2'b00};          // salto inmediato
    assign pc_src     = branch & zero;

    mux2 #(32) mux_branch (.d0(pc_plus4),      .d1(br_target),  .sel(pc_src), .y(pc_branch_sel));
    mux2 #(32) mux_jump   (.d0(pc_branch_sel), .d1(jmp_target), .sel(jump),   .y(pc_next));

    // ---------------- Modulos ----------------
    pc_reg u_pc (.clk(clk), .rst(rst), .next_pc(pc_next), .pc(pc_cur));

    imem u_imem (.addr(pc_cur), .instr(instr));

    control_unit u_ctrl (
        .op(op), .reg_dst(reg_dst), .alu_src(alu_src), .mem_to_reg(mem_to_reg),
        .reg_write(reg_write), .mem_read(mem_read), .mem_write(mem_write),
        .branch(branch), .jump(jump), .ext_op(ext_op), .alu_op(alu_op)
    );

    mux2 #(5) mux_regdst (.d0(rt), .d1(rdreg), .sel(reg_dst), .y(wr_addr));

    regfile u_rf (
        .clk(clk), .we(reg_write), .ra1(rs), .ra2(rt),
        .wa(wr_addr), .wd(wr_data), .rd1(rd1), .rd2(rd2)
    );

    ext u_ext (.imm(imm16), .zero_ext(ext_op), .out(imm_ext));

    mux2 #(32) mux_alusrc (.d0(rd2), .d1(imm_ext), .sel(alu_src), .y(alu_b));

    alu_control u_aluctl (.aluop(alu_op), .funct(funct), .ctl(alu_ctl));

    alu u_alu (.a(rd1), .b(alu_b), .ctl(alu_ctl), .result(alu_y), .zero(zero));

    dmem u_dmem (
        .clk(clk), .we(mem_write), .re(mem_read),
        .addr(alu_y), .wd(rd2), .rd(mem_rd)
    );

    mux2 #(32) mux_memtoreg (.d0(alu_y), .d1(mem_rd), .sel(mem_to_reg), .y(wr_data));
endmodule
