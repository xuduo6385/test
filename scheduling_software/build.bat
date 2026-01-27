@echo off
chcp 65001 >nul
echo ==========================================
echo 排班软件打包脚本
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
pip install -r requirements.txt

echo.
echo 正在打包为exe...
echo.

REM 使用PyInstaller打包
pyinstaller --noconfirm ^
    --onefile ^
    --windowed ^
    --name "排班软件" ^
    --icon "icon.ico" ^
    --add-data "holidays.py;." ^
    --add-data "scheduler.py;." ^
    --add-data "exporter.py;." ^
    --add-data "gui.py;." ^
    --hidden-import "PyQt5" ^
    --hidden-import "PyQt5.QtWidgets" ^
    --hidden-import "PyQt5.QtCore" ^
    --hidden-import "PyQt5.QtGui" ^
    --hidden-import "openpyxl" ^
    --hidden-import "reportlab" ^
    main.py

if errorlevel 1 (
    echo.
    echo 打包失败！
    pause
    exit /b 1
)

echo.
echo ==========================================
echo 打包成功！
echo exe文件位于: dist\排班软件.exe
echo ==========================================
pause
