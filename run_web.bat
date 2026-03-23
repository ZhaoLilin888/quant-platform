@echo off
REM 启动量化回测平台 Web UI (Windows)

cd /d "%~dp0"

REM 检查虚拟环境
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
echo 检查依赖...
pip install -e . streamlit plotly -q

REM 启动应用
echo 启动 Web 应用...
streamlit run web/app.py --server.port 8501
