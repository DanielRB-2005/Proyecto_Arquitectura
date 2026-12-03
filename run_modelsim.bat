@echo off
REM ============================================================
REM  Compila y simula el datapath MIPS con ModelSim.
REM  Doble clic para ejecutar (o desde una consola: run_modelsim.bat)
REM  Pasos: compila -> tb_cases -> tb_program -> reporte -> ondas
REM ============================================================
setlocal
cd /d "%~dp0"

REM Si vsim no esta en el PATH, quita "REM" de la siguiente linea y ajusta la ruta:
REM set "PATH=C:\intelFPGA\20.1\modelsim_ase\win32aloem;%PATH%"

where vsim >nul 2>nul
if errorlevel 1 (
  echo [ERROR] No se encontro vsim. Agrega la carpeta de ModelSim al PATH
  echo         o edita este archivo y ajusta la ruta en la linea "set PATH".
  pause
  exit /b 1
)

if not exist build mkdir build
if exist work rmdir /s /q work

echo.
echo === 1/4 Compilando ===
vlib work >nul
vlog +incdir+. src\alu.v src\alu_control.v src\control_unit.v src\regfile.v src\pc_reg.v src\imem.v src\dmem.v src\mux2.v src\ext.v src\mips_single.v tb\tb_cases.v tb\tb_program.v > build\compile.log 2>&1
if errorlevel 1 (
  type build\compile.log
  echo.
  echo [ERROR] Fallo la compilacion. Revisa build\compile.log
  pause
  exit /b 1
)
echo Compilacion correcta.

echo.
echo === 2/4 Pruebas por instruccion (tb_cases) ===
vsim -c -voptargs=+acc work.tb_cases -do "run -all; quit -f" > build\cases.log 2>&1
findstr /C:"RESULTADO" build\cases.log

echo.
echo === 3/4 Programa completo (tb_program) ===
vsim -c -voptargs=+acc work.tb_program -do "run -all; quit -f" > build\program.log 2>&1
findstr /C:"RESULTADO" build\program.log

echo.
echo === 4/4 Reporte web ===
where python >nul 2>nul
if errorlevel 1 (
  echo Python no esta instalado: se omite la actualizacion de docs\index.html
) else (
  python tools\build_report.py
)

echo.
echo Logs guardados en la carpeta build\ (cases.log, program.log)
choice /C SN /M "Abrir las formas de onda en ModelSim"
if errorlevel 2 goto fin
vsim -voptargs=+acc work.tb_program -do waves.do

:fin
endlocal
