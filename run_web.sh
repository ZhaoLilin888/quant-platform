#!/bin/bash
# 启动量化回测平台 Web UI

cd "$(dirname "$0")"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "检查依赖..."
pip install -e . streamlit plotly -q

# 启动应用
echo "启动 Web 应用..."
streamlit run web/app.py --server.port 8501 --server.address 0.0.0.0
