#!/bin/bash
# Khởi chạy cả API server + Telegram bot

echo "🚗 Khởi động Bot Phạt Nguội..."

# Chạy API server (Node.js) background
echo "📡 Khởi động API server (port 3000)..."
cd api-source && npm install && node server.js &
API_PID=$!
cd ..

# Đợi API server sẵn sàng
sleep 3

# Chạy Telegram bot (Python)
echo "🤖 Khởi động Telegram bot..."
python3 bot.py

# Cleanup khi tắt
kill $API_PID 2>/dev/null
