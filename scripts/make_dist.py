"""
scripts/make_dist.py
Собирает dist/ — только то, что должно быть видно снаружи.

Зачем: сайт публикуется из корня репозитория, поэтому по прямым адресам
отдаются и scripts/, и data/, и служебные файлы. dist/ — белый список: чего в
нём нет, того нет и на сайте.

Пока это ТОЛЬКО заготовка. Публикация по-прежнему идёт из корня; переключение
делает владелец в Cloudflare Pages (build command «python scripts/make_dist.py»,
output directory «dist»).

    python scripts/make_dist.py
"""

import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DIST = RACINE / "dist"
DOSSIERS = ["en", "fr", "static"]
FICHIERS = ["index.html", "404.html", "sitemap.xml", "robots.txt", "_redirects"]
OPTIONNELS = ["_headers"]
INTERDITS = {"_obsolete", "scripts", "data", "tests", ".git", ".wrangler"}


def main() -> int:
    manquants = [n for n in DOSSIERS + FICHIERS if not (RACINE / n).exists()]
    if manquants:
        print("нет в репозитории:", ", ".join(manquants))
        return 1
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for nom in DOSSIERS:
        shutil.copytree(RACINE / nom, DIST / nom)
    for nom in FICHIERS + [n for n in OPTIONNELS if (RACINE / n).exists()]:
        shutil.copy2(RACINE / nom, DIST / nom)
    fuites = [p for p in DIST.rglob("*") if INTERDITS & set(p.relative_to(DIST).parts) or p.suffix == ".py"]
    if fuites:
        print("лишнее в dist/:", *fuites[:5])
        return 1
    n = sum(1 for p in DIST.rglob("*") if p.is_file())
    print(f"dist/: {n} файлов")
    return 0


if __name__ == "__main__":
    sys.exit(main())
