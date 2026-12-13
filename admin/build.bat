@echo off
rem 中药学管理工具 构建脚本（Windows 上双击或命令行运行）
rem 依赖：.NET Framework 4.8（Win10/11 自带）+ 任意 C# 编译器
rem 本脚本默认用 dotnet SDK 自带的 Roslyn csc；没装 SDK 就用系统 csc（C# 5 语法兼容性见 README）

setlocal
set ROOT=%~dp0
set REF=C:\Program Files (x86)\Reference Assemblies\Microsoft\Framework\.NETFramework\v4.8
set CSC=%ProgramFiles%\dotnet\sdk\10.0.301\Roslyn\bincore\csc.exe
if not exist "%CSC%" set CSC=C:\Program Files\dotnet\sdk\10.0.301\Roslyn\bincore\csc.exe
if not exist "%CSC%" (
  echo [!] 找不到 Roslyn csc，改用系统 csc（仅支持 C# 5 语法，可能编译失败）
  set CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe
)

if not exist "%ROOT%dist" mkdir "%ROOT%dist"

"%CSC%" -nologo -target:winexe -langversion:latest -out:"%ROOT%dist\zhongyao-admin.exe" -win32manifest:"%ROOT%app.manifest" ^
  -r:"%REF%\mscorlib.dll" -r:"%REF%\System.dll" -r:"%REF%\System.Core.dll" ^
  -r:"%REF%\System.Drawing.dll" -r:"%REF%\System.Windows.Forms.dll" -r:"%REF%\System.Web.Extensions.dll" ^
  "%ROOT%AdminTool.cs"

if errorlevel 1 ( echo [x] 构建失败 & exit /b 1 )
echo [ok] 输出：%ROOT%dist\zhongyao-admin.exe
endlocal
