import os
import time
import winreg
from pathlib import Path

def get_steam_path():
    try:
        reg_key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Valve\Steam"
        )
        steam_path, _ = winreg.QueryValueEx(reg_key, "SteamPath")
        return Path(steam_path)
    except Exception:
        raise RuntimeError("Не удалось найти Steam через реестр")


def get_downloading_appid(steam_path):
    downloading_dir = os.path.join(steam_path, "steamapps", "downloading")
    if not os.path.exists(downloading_dir):
        return None
    dirs = [d for d in os.listdir(downloading_dir) if d.isdigit()]
    if not dirs:
        return None
    dirs.sort(key=lambda d: os.path.getmtime(os.path.join(downloading_dir, d)), reverse=True)
    return int(dirs[0])

def get_game_name(appid, steam_path):
    if not appid:
        return None
    manifest_paths = [
        os.path.join(steam_path, "steamapps", f"appmanifest_{appid}.acf"),
        os.path.join(steam_path, "steamapps", "downloading", str(appid), f"appmanifest_{appid}.acf")
    ]
    for manifest_path in manifest_paths:
        if os.path.isfile(manifest_path):
            with open(manifest_path, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if '"name"' in line:
                        parts = line.strip().split('"')
                        if len(parts) >= 4:
                            return parts[3]
    return None

def get_speed_mbs(log_path):
    if not os.path.isfile(log_path):
        return 0.0
    try:
        with open(log_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            file_size = f.tell()
            f.seek(max(0, file_size - 10000))
            content = f.read().decode("utf-8", errors="ignore")
        log_lines = content.strip().splitlines()
        for line in reversed(log_lines):
            if "Current download rate:" in line:
                try:
                    rate_part = line.split("Current download rate:")[1].strip()
                    rate_value = float(rate_part.split()[0].replace(',', '.'))
                    return rate_value / 8
                except:
                    return 0.0
    except:
        return 0.0
    return 0.0

def get_status(speed, appid, was_active):
    if speed > 0:
        return "Загрузка", True
    if appid:
        return "Пауза", False
    if was_active:
        return "Завершено", False
    return "Бездействие", False


steam_path = get_steam_path()
log_path = os.path.join(steam_path, "logs", "content_log.txt")
was_active = False



sleep_time = 60 # в секундах
duration = 5 # в разах

print("Отслеживание загрузки запущено\n")

for minute in range(1, duration + 1):
    appid = get_downloading_appid(steam_path)
    game = get_game_name(appid, steam_path) or "Неизвестно"
    speed = get_speed_mbs(log_path)
    status, was_active = get_status(speed, appid, was_active)

    print(f"[{minute} минута] Игра: {game}")
    print(f"Статус: {status}")
    print(f"Скорость загрузки: {speed:.2f} MB/s\n")

    if minute < duration:
        try:
            time.sleep(sleep_time)
        except KeyboardInterrupt:
            print("Прервано пользователем.")
            break
