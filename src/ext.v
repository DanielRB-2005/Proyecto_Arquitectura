// Extensor de inmediato de 16 a 32 bits.
// zero_ext = 0: extension con signo (addi, slti, lw, sw, beq)
// zero_ext = 1: extension con ceros (andi, ori)
module ext (
    input  [15:0] imm,
    input         zero_ext,
    output [31:0] out
);
    assign out = zero_ext ? {16'd0, imm} : {{16{imm[15]}}, imm};
endmodule
