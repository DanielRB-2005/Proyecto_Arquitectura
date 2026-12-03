// Memoria de instrucciones: 256 palabras de 32 bits (1 KiB).
// Organizada por palabras: indice = PC / 4 (addr[9:2]). Lectura combinacional.
// Se precarga desde el testbench ($readmemh) con tests/prog.hex.
module imem (
    input  [31:0] addr,
    output [31:0] instr
);
    reg [31:0] mem [0:255];
    integer i;

    initial begin
        for (i = 0; i < 256; i = i + 1) mem[i] = 32'd0;
    end

    assign instr = mem[addr[9:2]];
endmodule
