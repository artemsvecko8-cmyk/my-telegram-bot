import os
import time
import json
import urllib.request
import urllib.parse
import yt_dlp

# Ваш рабочий токен
TOKEN = "7579787472:AAGcpGYC04xtqskjDELnAog-vOnUAFAzPRM"
API_URL = f"https://telegram.org{TOKEN}/"

def send_message(chat_id, text):
    url = API_URL + "sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    try:
        urllib.request.urlopen(url, data=data)
    except:
        pass

def delete_message(chat_id, message_id):
    url = API_URL + "deleteMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "message_id": message_id}).encode("utf-8")
    try:
        urllib.request.urlopen(url, data=data)
    except:
        pass

def send_video(chat_id, filepath):
    url = API_URL + "sendVideo"
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    # Формируем multipart/form-data вручную для отправки файла
    parts = []
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'.encode('utf-8'))
    
    filename = os.path.basename(filepath)
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="video"; filename="{filename}"\r\nContent-Type: video/mp4\r\n\r\n'.encode('utf-8'))
    
    with open(filepath, 'rb') as f:
        parts.append(f.read())
        
    parts.append(f'\r\n--{boundary}--\r\n'.encode('utf-8'))
    body = b"".join(parts)
    
    req = urllib.request.Request(url, data=body)
    req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')
    try:
        urllib.request.urlopen(req)
        return True
    except Exception as e:
        print("Ошибка отправки видео в Telegram:", e)
        return False

def check_updates(offset):
    url = API_URL + f"getUpdates?offset={offset}&timeout=10"
    try:
        response = urllib.request.urlopen(url, timeout=15)
        return json.loads(response.read().decode("utf-8"))
    except:
        return None

def process_message(msg):
    chat_id = msg["chat"]["id"]
    text = msg.get("text", "")
    
    if text == "/start":
        send_message(chat_id, "Привет! Пришли мне ссылку на видео (TikTok, Shorts, YouTube), и я пришлю тебе файл без подписок!")
        return

    if not text.startswith(("http://", "https://")):
        send_message(chat_id, "Пожалуйста, отправьте корректную ссылку.")
        return

    # Отправляем статус
    status_url = API_URL + "sendMessage"
    status_data = urllib.parse.urlencode({"chat_id": chat_id, "text": "🔄 Скачиваю видео, подождите..."}).encode("utf-8")
    try:
        status_res = json.loads(urllib.request.urlopen(status_url, data=status_data).read().decode("utf-8"))
        status_id = status_res["result"]["message_id"]
    except:
        status_id = None

    ydl_opts = {
        'format': 'mp4/best',
        'outtmpl': 'video_%(id)s.%(ext)s',
        'max_filesize': 45 * 1024 * 1024,
        'quiet': True
    }

    filename = None
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(text, download=True)
            filename = ydl.prepare_filename(info)
            if not os.path.exists(filename):
                filename = filename.rsplit('.', 1)[0] + '.mp4'

        success = send_video(chat_id, filename)
        if not success:
            send_message(chat_id, "❌ Не удалось отправить файл. Возможно, он слишком большой.")
        
        if status_id:
            delete_message(chat_id, status_id)
            
    except Exception as e:
        if status_id:
            delete_message(chat_id, status_id)
        send_message(chat_id, f"❌ Ошибка скачивания видео.")
    finally:
        if filename and os.path.exists(filename):
            os.remove(filename)

def main():
    print("Бот успешно запущен и ждет ссылок!")
    offset = 0
    while True:
        updates = check_updates(offset)
        if updates and updates.get("ok") and updates.get("result"):
            for update in updates["result"]:
                offset = update["update_id"] + 1
                if "message" in update:
                    process_message(update["message"])
        time.sleep(1)

if __name__ == '__main__':
    main()
                 
