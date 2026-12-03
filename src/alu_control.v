// Control de ALU: combina ALUOp (de la unidad de control) con funct.
// ALUOp: 000 suma (lw/sw/addi) | 001 resta (beq) | 010 tipo R (usa funct)
//        011 slt (slti) | 100 and (andi) | 101 or (ori)
module alu_control (
    input      [2:0] aluop,
    input      [5:0] funct,
    output reg [3:0] ctl
);
    always @* begin
        case (aluop)
            3'b000: ctl = 4'b0010;
            3'b001: ctl = 4'b0110;
            3'b010: begin
                case (funct)
                    6'b100000: ctl = 4'b0010; // add
                    6'b100010: ctl = 4'b0110; // sub
                    6'b100100: ctl = 4'b0000; // and
                    6'b100101: ctl = 4'b0001; // or
                    6'b101010: ctl = 4'b0111; // slt
                    default:   ctl = 4'b1111; // funct no soportado -> resultado 0
                endcase
            end
            3'b011: ctl = 4'b0111;
            3'b100: ctl = 4'b0000;
            3'b101: ctl = 4'b0001;
            default: ctl = 4'b1111;
        endcase
    end
endmodule
