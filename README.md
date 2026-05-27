# Claude AI Usage Widget

macOS Menu Bar Widget สำหรับดู Usage ของ Claude.ai Pro Plan แบบ Real-time

---

## ภาพรวม

Widget นี้จะแสดงข้อมูล Usage ของ Claude.ai Pro ใน Menu Bar ของ macOS โดยดึงข้อมูลจาก Internal API ของ claude.ai ผ่าน Session Cookie — **ไม่มีการใช้ Claude Token / ไม่มีค่าใช้จ่ายเพิ่มเติม**

### ข้อมูลที่แสดง
- **Current session** — Usage ของ 5 ชั่วโมงล่าสุด (%) + เวลา reset
- **All models** — Usage รายสัปดาห์ (%) + เวลา reset
- **Claude Design** — Usage ของ Opus รายสัปดาห์ (%) + เวลา reset
- **Last updated** — เวลาที่ดึงข้อมูลล่าสุด

### Features
- แสดงผลใน Menu Bar พร้อม % usage
- Progress bar แบบ Emoji ที่เปลี่ยนสีตาม Usage (🟦 ปกติ / 🟨 50%+ / 🟥 70%+)
- แจ้งเตือนผ่าน macOS Notification เมื่อ Usage ถึง 70%
- Auto-refresh ทุก 3 นาที
- Single-instance guard (รันซ้ำไม่ได้)
- Auto-start เมื่อ Login เข้า macOS (ต้องตั้งค่า)

---

## Requirements

- macOS (Apple Silicon หรือ Intel)
- Python 3.10 ขึ้นไป
- Claude.ai **Pro Plan** (ต้องมี Session Cookie)

### Python Packages
```
rumps>=0.4.0
requests>=2.28.0
```

ติดตั้ง:
```bash
pip3 install rumps requests --break-system-packages
```

---

## โครงสร้างไฟล์

```
AI_Widget/
├── app.py           ← Menu Bar App หลัก (รันไฟล์นี้)
├── claude_api.py    ← ดึงข้อมูลจาก claude.ai API
├── config.py        ← จัดการ Credentials (เก็บใน JSON file)
├── debug_api.py     ← Script ทดสอบ API (สำหรับ debug)
└── requirements.txt
```

**Credentials file:** `~/.claude_widget_config.json` (สร้างอัตโนมัติ, permission 600)

---

## วิธีใช้งาน

### 1. รับ Session Key จาก claude.ai

Session Key คือ Cookie ที่ใช้ยืนยันตัวตนกับ claude.ai — **ห้ามแชร์กับคนอื่น**

**วิธีดึง Session Key:**
1. เปิด [claude.ai](https://claude.ai) และ Login
2. กด `⌘ + Option + I` เปิด Developer Tools
3. ไปที่ **Application** tab → **Cookies** → `https://claude.ai`
4. หา `sessionKey` แล้ว copy ค่าใน **Value** column

ค่าจะมีหน้าตาประมาณ: `sk-ant-sid02-xxxxx...`

### 2. ตั้งค่า Widget

```bash
cd /Users/admin/Desktop/ai-claude/AI_Widget
python3 app.py &
```

เมื่อ Widget ขึ้น Menu Bar แล้ว:
1. คลิกที่ Widget → **⚙ Setup Cookie…**
2. Paste Session Key ลงไป → กด **Save**

Widget จะดึงข้อมูลและแสดงผลทันที

### 3. รัน Widget

```bash
# รันแบบ Background (แนะนำ)
python3 /Users/admin/Desktop/ai-claude/AI_Widget/app.py &

# ปิด Widget
pkill -f "python3 app.py"
```

---

## Auto-Start เมื่อ Login (Launch Agent)

ตั้งค่าครั้งเดียว Widget จะรันอัตโนมัติทุกครั้งที่ Login เข้า macOS

**ไฟล์ Launch Agent:** `~/Library/LaunchAgents/com.claudewidget.app.plist`

```bash
# เปิดใช้งาน Auto-start
launchctl load ~/Library/LaunchAgents/com.claudewidget.app.plist

# ปิดใช้งาน Auto-start
launchctl unload ~/Library/LaunchAgents/com.claudewidget.app.plist
```

**Log file:** `/tmp/claude_widget.log`

---

## การทำงานภายใน

```
Widget (ทุก 3 นาที)
    │
    ├─► GET https://claude.ai/api/account
    │       → ดึง org_id ของ Pro Plan
    │
    └─► GET https://claude.ai/api/organizations/{org_id}/usage
            → ดึง utilization % และ reset time
            → แสดงผลใน Menu Bar
```

**API Endpoints ที่ใช้:**

| Endpoint | ข้อมูลที่ได้ |
|---|---|
| `/api/account` | org_id, user info, plan capabilities |
| `/api/organizations/{org_id}/usage` | five_hour, seven_day, seven_day_omelette (Opus), extra_usage |

**ไม่มีการส่งข้อมูลไปให้ Claude Model — ไม่คิด Token ทั้งสิ้น**

---

## API Response Structure

```json
{
  "five_hour": {
    "utilization": 32.0,
    "resets_at": "2026-05-27T05:30:00Z"
  },
  "seven_day": {
    "utilization": 9.0,
    "resets_at": "2026-06-01T18:00:00Z"
  },
  "seven_day_omelette": {
    "utilization": 12.0,
    "resets_at": "2026-06-01T18:00:00Z"
  },
  "extra_usage": {
    "is_enabled": true,
    "monthly_limit": 2500,
    "used_credits": 14.0,
    "utilization": 0.56,
    "currency": "USD"
  }
}
```

`utilization` = เปอร์เซ็นต์ที่ใช้ไป (0–100)

---

## การแจ้งเตือน

Widget จะส่ง macOS Notification เมื่อ Usage ถึง **70%** โดย:
- แจ้งเตือน **ครั้งเดียวต่อรอบ** (ไม่ spam)
- Reset การแจ้งเตือนเมื่อ Usage ลดลงต่ำกว่า 70%
- แจ้งแยกกัน 3 ประเภท: Current session / All models / Claude Design

หาก Notification ไม่ขึ้น ให้ตรวจสอบ:
- **System Settings** → **Notifications** → **Python** → เปิด Allow Notifications

---

## การตั้งค่า

แก้ไขค่าได้ที่ต้น `app.py`:

```python
REFRESH_INTERVAL = 180   # ความถี่ในการดึงข้อมูล (วินาที) — ปัจจุบัน 3 นาที
WARN_THRESHOLD   = 70    # % ที่จะแจ้งเตือน
BAR_W            = 10    # จำนวน Square ใน Progress Bar
```

---

## Troubleshooting

**Widget ไม่ขึ้น Menu Bar**
```bash
# ตรวจสอบว่ารันอยู่ไหม
pgrep -f "python3 app.py"

# ดู error log
cat /tmp/claude_widget.log
```

**Auth failed / ข้อมูลไม่โหลด**
- Session Key หมดอายุ → ต้อง Login ใหม่แล้วดึง Session Key ใหม่
- คลิก Widget → **⚙ Setup Cookie…** → ใส่ Key ใหม่

**Widget ขึ้น 2 ตัว**
```bash
pkill -f "python3 app.py"
python3 /Users/admin/Desktop/ai-claude/AI_Widget/app.py &
```

**ลบ Credentials**
```bash
rm ~/.claude_widget_config.json
```

---

## ข้อควรระวัง

- **Session Key เป็นข้อมูลลับ** — ห้าม Commit ขึ้น Git หรือแชร์กับคนอื่น
- Session Key มีอายุ และจะหมดอายุเมื่อ Logout จาก claude.ai
- Widget ใช้ Internal API ของ claude.ai ซึ่งไม่ใช่ Public API — อาจเปลี่ยนแปลงได้ในอนาคต
- ทดสอบกับ Claude.ai **Pro Plan** เท่านั้น

---

## License

Personal use only — not affiliated with Anthropic
