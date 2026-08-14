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
echo [提示] 文件夹模式更稳定，推荐使用。
echo.

pyinstaller ^
    --onedir ^
    --windowed ^
    --name "大肥鱼桌宠" ^
    --add-data "assets;assets" ^
    --icon "NUL" ^
    --noconfirm ^
    --clean ^
    desktop_pet.py

echo.
if errorlevel 1 (
    echo [错误] 打包失败！请检查错误信息。
) else (
    echo [完成] 打包成功！
    echo [位置] 可执行文件在 dist\大肥鱼桌宠\ 大肥鱼桌宠.exe
    echo.
    echo 提示：整个 dist\大肥鱼桌宠\ 文件夹就是完整的程序，
    echo       可以直接复制到其他电脑运行。
)
echo.
pause
