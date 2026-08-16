@echo off
chcp 65001 >nul
echo ============================================
echo   大肥鱼桌宠 - 打包脚本（文件夹模式）
echo ============================================
echo.

:: 检查 PyInstaller
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装 PyInstaller...
    pip install pyinstaller
)

echo [打包] 开始打包桌面宠物（文件夹模式）...
echo.

pyinstaller ^
    --onedir ^
    --windowed ^
    --name "DaFeiYuPet-v1.0.0" ^
    --add-data "assets;assets" ^
    --icon "icon.ico" ^
    --noconfirm ^
    --clean ^
    desktop_pet.py

echo.
if errorlevel 1 (
    echo [错误] 打包失败！请检查错误信息。
) else (
    echo [完成] 打包成功！
    echo [位置] 可执行文件在 dist\DaFeiYuPet-v1.0.0\DaFeiYuPet-v1.0.0.exe
    echo.
    echo 提示：整个 dist\DaFeiYuPet-v1.0.0\ 文件夹就是完整的程序，
    echo       可以直接复制到其他电脑运行。
)
echo.
pause
