"""
Проверяет, какие ссылки из links.json работают, и собирает data.js для сайта.

Запуск:  python3 build.py
Запускай после того, как добавил/изменил ссылки в links.json
(и время от времени — чтобы статусы онлайн/офлайн были свежими).
"""

import json
import ssl
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).parent
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 Chrome/130 Safari/537.36"

# На Маке у Python часто нет сертификатов — пробуем certifi, если он есть
try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()


def check(url):
    """online: сайт ответил (даже если 403 — значит живой, просто не любит ботов).
    offline: не открылся, 404/410 или ошибка сервера 5xx."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception:
        return False
    return code < 500 and code not in (404, 410)


def main():
    data = json.loads((HERE / "links.json").read_text(encoding="utf-8"))
    links = data["links"]
    today = date.today().isoformat()
    for l in links:
        l.setdefault("added", today)

    print(f"Проверяю {len(links)} ссылок...")
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda l: check(l["url"]), links))
    for l, ok in zip(links, results):
        l["online"] = ok
        if not ok:
            print(f"  ✗ офлайн: {l['name']}  {l['url']}")

    # даты добавления сохраняем обратно, чтобы работала метка «новое»
    src = json.loads((HERE / "links.json").read_text(encoding="utf-8"))
    for s, l in zip(src["links"], links):
        s.setdefault("added", l["added"])
    (HERE / "links.json").write_text(json.dumps(src, ensure_ascii=False, indent=2), encoding="utf-8")

    data["checked"] = datetime.now().strftime("%d.%m.%Y %H:%M")
    js = "// Сгенерировано build.py — не редактируй руками, правь links.json\n"
    js += "window.RUC_DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n"
    (HERE / "data.js").write_text(js, encoding="utf-8")
    on = sum(results)
    print(f"Готово: онлайн {on}, офлайн {len(links) - on}. Файл data.js обновлён.")


if __name__ == "__main__":
    main()
