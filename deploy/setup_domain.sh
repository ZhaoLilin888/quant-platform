#!/bin/bash
# 域名绑定和 HTTPS 配置脚本
# 域名: www.tradelearn.cloud

set -e

DOMAIN="www.tradelearn.cloud"
APP_PORT=8501

echo "========================================"
echo "  Quant Platform 域名配置脚本"
echo "  域名: $DOMAIN"
echo "========================================"

# 1. 安装 Nginx
echo "[1/5] 安装 Nginx..."
sudo apt update
sudo apt install -y nginx certbot python3-certbot-nginx

# 2. 创建 Nginx 配置
echo "[2/5] 创建 Nginx 配置..."
sudo tee /etc/nginx/sites-available/quant-platform << 'NGINX_CONF'
server {
    listen 80;
    server_name www.tradelearn.cloud tradelearn.cloud;

    # 重定向到 HTTPS
    return 301 https://www.tradelearn.cloud$request_uri;
}

server {
    listen 443 ssl http2;
    server_name tradelearn.cloud;

    # 重定向到 www
    return 301 https://www.tradelearn.cloud$request_uri;
}

server {
    listen 443 ssl http2;
    server_name www.tradelearn.cloud;

    # SSL 配置 (由 Certbot 自动填充)
    # ssl_certificate /etc/letsencrypt/live/www.tradelearn.cloud/fullchain.pem;
    # ssl_certificate_key /etc/letsencrypt/live/www.tradelearn.cloud/privkey.pem;

    # 安全头
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # 反向代理到 Streamlit
    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;

        # WebSocket 支持 (Streamlit 需要)
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Streamlit 静态资源
    location /static/ {
        proxy_pass http://127.0.0.1:8501/static/;
        expires 1d;
        add_header Cache-Control "public, immutable";
    }

    # Streamlit 健康检查
    location /_stcore/health {
        proxy_pass http://127.0.0.1:8501/_stcore/health;
        access_log off;
    }
}
NGINX_CONF

# 3. 启用站点
echo "[3/5] 启用站点配置..."
sudo ln -sf /etc/nginx/sites-available/quant-platform /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# 测试 Nginx 配置
sudo nginx -t

# 4. 申请 SSL 证书
echo "[4/5] 申请 SSL 证书..."
echo "请确保域名已解析到服务器 IP: $(curl -s ifconfig.me)"
read -p "域名已解析完成? (y/n): " confirm

if [ "$confirm" = "y" ]; then
    sudo certbot --nginx -d www.tradelearn.cloud -d tradelearn.cloud \
        --non-interactive --agree-tos --email zhaolilin@126.com \
        --redirect
else
    echo "请先配置域名 DNS 解析，然后重新运行此脚本"
    exit 1
fi

# 5. 重启服务
echo "[5/5] 重启服务..."
sudo systemctl reload nginx
sudo systemctl enable nginx

# 设置证书自动续期
sudo systemctl enable certbot-renew.timer
sudo systemctl start certbot-renew.timer

echo ""
echo "========================================"
echo "  配置完成!"
echo "  访问地址: https://www.tradelearn.cloud"
echo "========================================"
