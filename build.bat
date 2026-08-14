@echo off
chcp 65001 >nul
echo ============================================
echo   大肥鱼桌宠 - 打包脚本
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
    --icon "NUL" ^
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
    echo 提示：运行时需要将 assets 文件夹放在 exe 同目录下，
    echo       或者使用 --onedir 模式打包（会生成文件夹）。
)
echo.
pause
