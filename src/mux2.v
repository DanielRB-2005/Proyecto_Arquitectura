// Multiplexor 2 a 1 de ancho parametrizable.
module mux2 #(parameter W = 32) (
    input  [W-1:0] d0,
    input  [W-1:0] d1,
    input          sel,
    output [W-1:0] y
);
    assign y = sel ? d1 : d0;
endmodule
