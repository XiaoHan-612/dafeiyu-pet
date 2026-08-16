@echo off
chcp 65001 >nul
echo ============================================
echo   大肥鱼桌宠 - 打包脚本（单文件模式）
echo ============================================
echo.

:: 检查 PyInstaller
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装 PyInstaller...
    pip install pyinstaller
)

echo [打包] 开始打包桌面宠物...
echo.

pyinstaller ^
    --onefile ^
    --windowed ^
    --name "大肥鱼桌宠" ^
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
    echo [位置] 可执行文件在 dist\大肥鱼桌宠.exe
    echo.
    echo 提示：单文件模式启动较慢，运行时需要将 assets 文件夹放在 exe 同目录。
)
echo.
pause
