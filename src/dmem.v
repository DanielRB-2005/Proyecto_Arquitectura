// Memoria de datos: 256 palabras de 32 bits (1 KiB), direccionada por byte
// con indice = direccion / 4 (addr[9:2]). Solo se usan direcciones alineadas a 4.
// Lectura combinacional (si mem_read), escritura en el flanco de subida.
module dmem (
    input         clk,
    input         we,
    input         re,
    input  [31:0] addr,
    input  [31:0] wd,
    output [31:0] rd
);
    reg [31:0] mem [0:255];
    integer i;

    initial begin
        for (i = 0; i < 256; i = i + 1) mem[i] = 32'd0;
    end

    assign rd = re ? mem[addr[9:2]] : 32'd0;

    always @(posedge clk) begin
        if (we) mem[addr[9:2]] <= wd;
    end
endmodule
