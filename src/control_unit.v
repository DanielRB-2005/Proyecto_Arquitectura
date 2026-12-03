// Unidad de control principal (decodifica opcode, instr[31:26]).
// Bus de salida ctrl[11:0] = {RegDst, ALUSrc, MemtoReg, RegWrite, MemRead,
//                             MemWrite, Branch, Jump, ExtOp, ALUOp[2:0]}
// ExtOp: 0 = extension con signo, 1 = extension con ceros.
module control_unit (
    input      [5:0] op,
    output           reg_dst,
    output           alu_src,
    output           mem_to_reg,
    output           reg_write,
    output           mem_read,
    output           mem_write,
    output           branch,
    output           jump,
    output           ext_op,
    output     [2:0] alu_op
);
    reg [11:0] c;

    always @* begin
        case (op)
            //            RDst ASrc M2R RW  MR  MW  Br  Jmp Ext ALUOp
            6'b000000: c = {1'b1,1'b0,1'b0,1'b1,1'b0,1'b0,1'b0,1'b0,1'b0,3'b010}; // tipo R
            6'b001000: c = {1'b0,1'b1,1'b0,1'b1,1'b0,1'b0,1'b0,1'b0,1'b0,3'b000}; // addi
            6'b001010: c = {1'b0,1'b1,1'b0,1'b1,1'b0,1'b0,1'b0,1'b0,1'b0,3'b011}; // slti
            6'b001100: c = {1'b0,1'b1,1'b0,1'b1,1'b0,1'b0,1'b0,1'b0,1'b1,3'b100}; // andi
            6'b001101: c = {1'b0,1'b1,1'b0,1'b1,1'b0,1'b0,1'b0,1'b0,1'b1,3'b101}; // ori
            6'b100011: c = {1'b0,1'b1,1'b1,1'b1,1'b1,1'b0,1'b0,1'b0,1'b0,3'b000}; // lw
            6'b101011: c = {1'b0,1'b1,1'b0,1'b0,1'b0,1'b1,1'b0,1'b0,1'b0,3'b000}; // sw
            6'b000100: c = {1'b0,1'b0,1'b0,1'b0,1'b0,1'b0,1'b1,1'b0,1'b0,3'b001}; // beq
            6'b000010: c = {1'b0,1'b0,1'b0,1'b0,1'b0,1'b0,1'b0,1'b1,1'b0,3'b000}; // j
            default:   c = 12'b0;                                                  // sin efecto
        endcase
    end

    assign {reg_dst, alu_src, mem_to_reg, reg_write, mem_read,
            mem_write, branch, jump, ext_op, alu_op} = c;
endmodule
