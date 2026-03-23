#!/bin/bash
# 启动 Quant Platform 服务 (后台运行)

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR"

# 停止已有进程
pkill -f "streamlit run web/app.py" 2>/dev/null || true
sleep 2

# 启动服务 (nohup 后台运行)
echo "启动 Quant Platform..."
nohup streamlit run web/app.py \
    --server.port 8501 \
    --server.address 127.0.0.1 \
    --server.headless true \
    --browser.gatherUsageStats false \
    > logs/streamlit.log 2>&1 &

echo "服务已启动，PID: $!"
echo "日志文件: $SCRIPT_DIR/logs/streamlit.log"
echo "访问地址: https://www.tradelearn.cloud"

# 创建日志目录
mkdir -p logs
