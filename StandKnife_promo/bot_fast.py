import json
import os
import time
import requests

# --- НАСТРОЙКИ ---
API_URL = "https://standknife.org/api/promos"
BOT_TOKEN = "8761854989:AAHYEYc_r7U9dfoS2vdYaZpseBGqp9DR2gE"
CHANNEL_ID = "-1003596112102"  # или -100...
CHECK_INTERVAL = 60  # секунд между проверками
STORAGE_FILE = "sent_codes.json"


def load_sent_codes():
    if os.path.exists(STORAGE_FILE):
        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_sent_codes(codes):
    with open(STORAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(codes)), f, ensure_ascii=False, indent=2)


def fetch_promo_data():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
    }
    resp = requests.get(API_URL, headers=headers, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    items = []

    case_info = data.get("case") or {}
    if case_info.get("code"):
        items.append({
            "key": "case",
            "title": "Игровой кейс",
            "code": case_info["code"],
            "remaining": case_info.get("remaining"),
        })

    temp_info = data.get("temporary") or {}
    if temp_info.get("code"):
        hours = temp_info.get("hours", 24)
        items.append({
            "key": "temporary",
            "title": f"Предмет на {hours} ч.",
            "code": temp_info["code"],
            "remaining": temp_info.get("remaining"),
        })

    return items, data


def send_telegram_post(items):
    lines = ["🔥 **Новые промокоды StandKnife!**\n"]
    for item in items:
        rem_text = f" (осталось {item['remaining']})" if item["remaining"] is not None else ""
        lines.append(f"🎁 **{item['title']}**{rem_text}: `{item['code']}`")
    lines.append("\n⚠️ Количество активаций ограничено — забирай быстрее!")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": "\n".join(lines),
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }
    r = requests.post(url, json=payload, timeout=15)
    r.raise_for_status()


def main():
    sent_codes = load_sent_codes()
    print("Лёгкий бот запущен...")

    while True:
        try:
            items, raw = fetch_promo_data()
            new_items = [x for x in items if x["code"] not in sent_codes]

            if new_items:
                print("Новые коды:", [x["code"] for x in new_items])
                send_telegram_post(new_items)
                for x in new_items:
                    sent_codes.add(x["code"])
                save_sent_codes(sent_codes)
            else:
                next_check = raw.get("nextCheck")
                server_time = raw.get("serverTime")
                if isinstance(next_check, (int, float)) and isinstance(server_time, (int, float)) and next_check > server_time:
                    wait_sec = max(10, int((next_check - server_time) / 1000))
                    print(f"Новых кодов нет. По ответу сервера до проверки ~{wait_sec} сек.")
                else:
                    print("Новых кодов нет.")

        except Exception as e:
            print("Ошибка:", e)

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
