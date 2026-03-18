# 🚗 Bot Kiểm Tra Phạt Nguội Toàn Quốc 🇻🇳

Clone của @phatnguoitoanquoc_bot

## Kiến trúc

```
User → Telegram Bot (Python) → API Server (Node.js) → csgt.vn
                                   ↓
                             Tesseract OCR (giải captcha)
```

## Tính năng

- ✅ Kiểm tra phạt nguội theo biển số (data thật từ csgt.vn)
- ✅ Auto giải captcha bằng Tesseract OCR
- ✅ Auto retry nếu captcha fail
- ✅ Hỗ trợ Ô tô, xe máy, xe đạp điện
- ✅ Đăng ký xe để theo dõi
- ✅ Thông báo vi phạm hàng ngày (8h sáng)

## Setup

### 1. Cài dependencies

```bash
# Node.js API server
cd api-source
npm install
cd ..

# Python Telegram bot
pip install -r requirements.txt

# Tesseract OCR (giải captcha)
# Ubuntu/Debian:
sudo apt install tesseract-ocr

# macOS:
brew install tesseract
```

### 2. Tạo Bot Telegram

1. Vào @BotFather trên Telegram
2. Gửi `/newbot`
3. Đặt tên: Phạt Nguội Bot
4. Copy token → dán vào `bot.py` dòng BOT_TOKEN

### 3. Chạy

```bash
# Cách 1: Chạy cả 2 (khuyên dùng)
chmod +x run.sh
./run.sh

# Cách 2: Chạy riêng
# Terminal 1: API server
cd api-source && node server.js

# Terminal 2: Bot
python3 bot.py
```

## API Endpoint

```
GET http://localhost:3000/api?licensePlate=30H47465
GET http://localhost:3000/api?licensePlate=59X1-12345&vehicleType=motorcycle
```

Response:
```json
{
  "licensePlate": "30H47465",
  "violations": [
    {
      "licensePlate": "30H47465",
      "plateColor": "Trắng",
      "vehicleType": "Ô tô",
      "violationTime": "10:30 15/03/2026",
      "violationLocation": "Ngã tư Hàng Xanh",
      "violationBehavior": "Vượt đèn đỏ",
      "status": "Chưa xử phạt",
      "detectionUnit": "Đội CSGT Hàng Xanh",
      "resolutionPlaces": [...]
    }
  ]
}
```

## Cấu trúc

```
phat-nguoi-bot/
├── bot.py              # Python Telegram bot
├── requirements.txt    # Python dependencies
├── run.sh              # Script chạy cả 2
├── api-source/         # Node.js API (clone từ GitHub)
│   ├── src/
│   │   ├── apiCaller.js              # Gọi csgt.vn + OCR captcha
│   │   ├── extractTrafficViotations.js  # Parse HTML kết quả
│   │   ├── server.js                 # Express API server
│   │   └── telegramBot.js            # Bot JS (không dùng)
│   └── package.json
├── phatnguoi.db        # SQLite (tự tạo)
└── README.md
```

## Lệnh Bot

- `/start` - Bắt đầu
- `/plate` - Đăng ký xe mới
- `/list` - Xem xe đã đăng ký
- `/check` - Kiểm tra phạt ngay
- `/remove` - Xóa xe
- Hoặc nhập biển số trực tiếp: `51A-12345`

## Deploy

```bash
# PM2 (Node.js)
cd api-source && pm2 start server.js --name phatnguoi-api

# Systemd (Python bot)
sudo cp phatnguoi-bot.service /etc/systemd/system/
sudo systemctl enable --now phatnguoi-bot
```

## Credit

API source: [anyideaz/phatnguoi-api](https://github.com/anyideaz/phatnguoi-api) (MIT)
