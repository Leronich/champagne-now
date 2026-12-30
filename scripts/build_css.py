"""
scripts/build_css.py
Склеивает consent.css + nav.css + styles.css в static/site.css — в том порядке,
в каком страницы подключали их по отдельности. Три блокирующих запроса
становятся одним.

Править нужно исходники, потом запустить этот скрипт. Две страницы квиза и
404.html по-прежнему берут исходные файлы: первым не нужен styles.css, у
второй другой порядок.

    python scripts/build_css.py
    python scripts/build_css.py --check     # 1, если site.css отстал
"""

import sys
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
SOURCES = ["consent.css", "nav.css", "styles.css"]


def construire() -> str:
    parties = ["/* Собран scripts/build_css.py. Править исходники, не этот файл. */\n"]
    for nom in SOURCES:
        texte = (STATIC / nom).read_bytes().decode("utf-8").replace("\r\n", "\n")
        parties.append(f"\n/* ==== {nom} ==== */\n{texte.rstrip()}\n")
    return "".join(parties)


def main() -> int:
    sortie, neuf = STATIC / "site.css", construire()
    if "--check" in sys.argv:
        actuel = sortie.read_bytes().decode("utf-8").replace("\r\n", "\n") if sortie.exists() else ""
        print("site.css актуален" if actuel == neuf else "site.css отстал от исходников")
        return 0 if actuel == neuf else 1
    sortie.write_bytes(neuf.encode("utf-8"))
    print(f"записано: site.css, {len(neuf.encode('utf-8'))} байт")
    return 0


if __name__ == "__main__":
    sys.exit(main())
