#!/bin/bash
# 停止 Quant Platform 服务

echo "停止 Quant Platform..."
pkill -f "streamlit run web/app.py" 2>/dev/null && echo "服务已停止" || echo "服务未运行"
