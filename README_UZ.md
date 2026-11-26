# Sakura Sushi Rolls Telegram bot

## Funksiyalar
- Sushi va KFC menyusi
- Savatcha va avtomatik hisob
- KFC uchun 250g, 500g, 750g, 1kg tanlash
- Ism, telefon, manzil, mo'ljal va izoh yig'ish
- Buyurtmani SQLite bazasiga saqlash
- Admin ID 775533674 ga buyurtma yuborish
- Admin tugmalari: qabul qilish, rad etish, tayyorlanmoqda, taksiga berildi, yetkazildi
- Mijozga buyurtma holati haqida xabar yuborish

## Ishga tushirish
1. Python 3.11 o'rnating.
2. `pip install -r requirements.txt`
3. `.env.example` nusxasini `.env` qiling va BOT_TOKEN ni kiriting.
4. Terminalda:
   - macOS/Linux: `export BOT_TOKEN="..."` va `export ADMIN_ID="775533674"`
   - Windows PowerShell: `$env:BOT_TOKEN="..."`; `$env:ADMIN_ID="775533674"`
5. `python bot.py`

## Eslatma
Tokenni hech kimga yubormang va GitHub'ga yuklamang. Hostingga joylaganda BOT_TOKEN va ADMIN_ID ni Environment Variables sifatida kiriting.
Bepul hosting xizmatlarining uyqu rejimi yoki limitlari bo'lishi mumkin. Bu loyiha hozircha deploy qilinmagan; hosting akkaunti va token egasi tomonidan sozlash talab qilinadi.

## Menyu
Sushi:
- Zapechonnyi 12 dona — 50,000 so'm
- Fujin 5 dona — 35,000 so'm
- Kappamaki 6 dona — 25,000 so'm
- Sakura Set — 100,000 so'm

KFC:
- Chicken Wings — 100,000 so'm/kg
- Chicken Fillet — 80,000 so'm/kg

Dostavka puli mahsulot summasiga qo'shilmaydi; mijoz haydovchiga alohida to'laydi.
