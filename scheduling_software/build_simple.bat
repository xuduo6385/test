@echo off
chcp 65001 >nul
echo ==========================================
echo 排班软件打包脚本（简化版）
echo ==========================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

echo 正在检查/安装依赖...
pip install PyQt5 openpyxl reportlab pyinstaller

echo.
echo 正在打包为exe...
echo.

REM 使用PyInstaller打包（简化版，不需要图标）
pyinstaller --noconfirm ^
    --onefile ^
    --windowed ^
    --name "排班软件" ^
    --hidden-import "PyQt5.sip" ^
    main.py

if errorlevel 1 (
    echo.
    echo 打包失败！请检查错误信息
    pause
    exit /b 1
)

echo.
echo ==========================================
echo 打包成功！
echo exe文件位于: dist\排班软件.exe
echo ==========================================
echo.
echo 提示：首次运行exe可能需要等待数秒
pause
