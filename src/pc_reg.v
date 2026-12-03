// Contador de programa: direccion de byte alineada a 4.
module pc_reg (
    input             clk,
    input             rst,
    input      [31:0] next_pc,
    output reg [31:0] pc
);
    initial pc = 32'd0;

    always @(posedge clk) begin
        if (rst) pc <= 32'd0;
        else     pc <= next_pc;
    end
endmodule
