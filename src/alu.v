// ALU de 32 bits.
// ctl: 0000 AND | 0001 OR | 0010 ADD | 0110 SUB | 0111 SLT (con signo)
module alu (
    input      [31:0] a,
    input      [31:0] b,
    input      [3:0]  ctl,
    output reg [31:0] result,
    output            zero
);
    always @* begin
        case (ctl)
            4'b0000: result = a & b;
            4'b0001: result = a | b;
            4'b0010: result = a + b;
            4'b0110: result = a - b;
            4'b0111: result = ($signed(a) < $signed(b)) ? 32'd1 : 32'd0;
            default: result = 32'd0;
        endcase
    end

    assign zero = (result == 32'd0);
endmodule
