// ---- Caso 1: add $t2,$t0,$t1 ----
begin_case(1, "add $t2,$t0,$t1", 32'h00000000, 32'h01095020, 12'b100100000010);
set_reg(5'd8, 32'h00000005);
set_reg(5'd9, 32'h00000007);
run_case;
check_reg(5'd10, 32'h0000000C);
check_pc(32'h00000004);
end_case;

// ---- Caso 2: sub $t2,$t0,$t1 ----
begin_case(2, "sub $t2,$t0,$t1", 32'h00000000, 32'h01095022, 12'b100100000010);
set_reg(5'd8, 32'h00000005);
set_reg(5'd9, 32'h00000007);
run_case;
check_reg(5'd10, 32'hFFFFFFFE);
check_pc(32'h00000004);
end_case;

// ---- Caso 3: slt $t2,$t0,$t1 ----
begin_case(3, "slt $t2,$t0,$t1", 32'h00000000, 32'h0109502A, 12'b100100000010);
set_reg(5'd8, 32'hFFFFFFFD);
set_reg(5'd9, 32'h00000002);
set_reg(5'd10, 32'h00000063);
run_case;
check_reg(5'd10, 32'h00000001);
check_pc(32'h00000004);
end_case;

// ---- Caso 4: slt $t2,$t0,$t1 ----
begin_case(4, "slt $t2,$t0,$t1", 32'h00000000, 32'h0109502A, 12'b100100000010);
set_reg(5'd8, 32'h00000002);
set_reg(5'd9, 32'hFFFFFFFD);
set_reg(5'd10, 32'h00000063);
run_case;
check_reg(5'd10, 32'h00000000);
check_pc(32'h00000004);
end_case;

// ---- Caso 5: or $t2,$t0,$t1 ----
begin_case(5, "or $t2,$t0,$t1", 32'h00000000, 32'h01095025, 12'b100100000010);
set_reg(5'd8, 32'h0F0F0F0F);
set_reg(5'd9, 32'h00FF00FF);
run_case;
check_reg(5'd10, 32'h0FFF0FFF);
check_pc(32'h00000004);
end_case;

// ---- Caso 6: and $t2,$t0,$t1 ----
begin_case(6, "and $t2,$t0,$t1", 32'h00000000, 32'h01095024, 12'b100100000010);
set_reg(5'd8, 32'h0F0F0F0F);
set_reg(5'd9, 32'h00FF00FF);
run_case;
check_reg(5'd10, 32'h000F000F);
check_pc(32'h00000004);
end_case;

// ---- Caso 7: addi $t0,$t1,-4 ----
begin_case(7, "addi $t0,$t1,-4", 32'h00000000, 32'h2128FFFC, 12'b010100000000);
set_reg(5'd9, 32'h0000000A);
run_case;
check_reg(5'd8, 32'h00000006);
check_pc(32'h00000004);
end_case;

// ---- Caso 8: slti $t0,$t1,-1 ----
begin_case(8, "slti $t0,$t1,-1", 32'h00000000, 32'h2928FFFF, 12'b010100000011);
set_reg(5'd9, 32'hFFFFFFFB);
run_case;
check_reg(5'd8, 32'h00000001);
check_pc(32'h00000004);
end_case;

// ---- Caso 9: slti $t0,$t1,-1 ----
begin_case(9, "slti $t0,$t1,-1", 32'h00000000, 32'h2928FFFF, 12'b010100000011);
set_reg(5'd9, 32'h00000003);
set_reg(5'd8, 32'h00000063);
run_case;
check_reg(5'd8, 32'h00000000);
check_pc(32'h00000004);
end_case;

// ---- Caso 10: andi $t0,$t1,0x8FF0 ----
begin_case(10, "andi $t0,$t1,0x8FF0", 32'h00000000, 32'h31288FF0, 12'b010100001100);
set_reg(5'd9, 32'hFFFFFFFF);
run_case;
check_reg(5'd8, 32'h00008FF0);
check_pc(32'h00000004);
end_case;

// ---- Caso 11: ori $t0,$t1,0x8001 ----
begin_case(11, "ori $t0,$t1,0x8001", 32'h00000000, 32'h35288001, 12'b010100001101);
set_reg(5'd9, 32'h10000000);
run_case;
check_reg(5'd8, 32'h10008001);
check_pc(32'h00000004);
end_case;

// ---- Caso 12: sw $t0,8($t1) ----
begin_case(12, "sw $t0,8($t1)", 32'h00000000, 32'hAD280008, 12'b010001000000);
set_reg(5'd8, 32'hDEADBEEF);
set_reg(5'd9, 32'h00000010);
run_case;
check_mem(32'h00000018, 32'hDEADBEEF);
check_pc(32'h00000004);
end_case;

// ---- Caso 13: sw $t0,-4($t1) ----
begin_case(13, "sw $t0,-4($t1)", 32'h00000000, 32'hAD28FFFC, 12'b010001000000);
set_reg(5'd8, 32'h01020304);
set_reg(5'd9, 32'h00000020);
run_case;
check_mem(32'h0000001C, 32'h01020304);
check_pc(32'h00000004);
end_case;

// ---- Caso 14: lw $t0,4($t1) ----
begin_case(14, "lw $t0,4($t1)", 32'h00000000, 32'h8D280004, 12'b011110000000);
set_reg(5'd9, 32'h00000008);
set_mem(32'h0000000C, 32'h12345678);
run_case;
check_reg(5'd8, 32'h12345678);
check_pc(32'h00000004);
end_case;

// ---- Caso 15: lw $t0,-8($t1) ----
begin_case(15, "lw $t0,-8($t1)", 32'h00000000, 32'h8D28FFF8, 12'b011110000000);
set_reg(5'd9, 32'h00000020);
set_mem(32'h00000018, 32'hAABBCCDD);
run_case;
check_reg(5'd8, 32'hAABBCCDD);
check_pc(32'h00000004);
end_case;

// ---- Caso 16: beq $t0,$t1,3 ----
begin_case(16, "beq $t0,$t1,3", 32'h00000020, 32'h11090003, 12'b000000100001);
set_reg(5'd8, 32'h00000009);
set_reg(5'd9, 32'h00000009);
run_case;
check_pc(32'h00000030);
end_case;

// ---- Caso 17: beq $t0,$t1,3 ----
begin_case(17, "beq $t0,$t1,3", 32'h00000020, 32'h11090003, 12'b000000100001);
set_reg(5'd8, 32'h00000001);
set_reg(5'd9, 32'h00000002);
run_case;
check_pc(32'h00000024);
end_case;

// ---- Caso 18: beq $t0,$t1,-2 ----
begin_case(18, "beq $t0,$t1,-2", 32'h00000040, 32'h1109FFFE, 12'b000000100001);
set_reg(5'd8, 32'h00000007);
set_reg(5'd9, 32'h00000007);
run_case;
check_pc(32'h0000003C);
end_case;

// ---- Caso 19: j 0x40 ----
begin_case(19, "j 0x40", 32'h00000010, 32'h08000040, 12'b000000010000);
run_case;
check_pc(32'h00000100);
end_case;

// ---- Caso 20: j 0x20 ----
begin_case(20, "j 0x20", 32'h10000008, 32'h08000020, 12'b000000010000);
run_case;
check_pc(32'h10000080);
end_case;

// ---- Caso 21: add $zero,$t0,$t1 ----
begin_case(21, "add $zero,$t0,$t1", 32'h00000000, 32'h01090020, 12'b100100000010);
set_reg(5'd8, 32'h00000005);
set_reg(5'd9, 32'h00000007);
run_case;
check_reg(5'd0, 32'h00000000);
check_pc(32'h00000004);
end_case;

// ---- Caso 22: addi $zero,$zero,5 ----
begin_case(22, "addi $zero,$zero,5", 32'h00000000, 32'h20000005, 12'b010100000000);
run_case;
check_reg(5'd0, 32'h00000000);
check_pc(32'h00000004);
end_case;

