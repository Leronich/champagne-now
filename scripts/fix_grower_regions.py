"""
scripts/fix_grower_regions.py
Переносит виноделов на страницы тех субрегионов, где они действительно сидят.

Что было не так
---------------
В списке «Worth Knowing» на /en/terroir/montagne-de-reims/ стояли три
хозяйства, и два из них к Монтань-де-Реймс отношения не имеют. Текст
противоречил сам себе прямо внутри одной строки:

    Pierre Gimonnet — «Rare Montagne de Reims producer focusing entirely
                       on estate fruit from Cuis»

Cuis — это Кот-де-Блан. Подтверждено 23.08.2026 сайтом самого хозяйства
(champagne-gimonnet.com: «les Gimonnet sont présents dans le village de
Cuis depuis le milieu du XVIIème siècle») и статьёй о коммуне («Cuis est
située à 7 km au sud d'Épernay, au nord de la côte des Blancs»,
premier cru, blanc de blancs).

    Marc Hébrart — «Four generations in Mareuil-sur-Aÿ»

Mareuil-sur-Aÿ — долина Марны: «Mareuil-sur-Ay est situé dans la vallée de
la Marne, au sud de la Montagne de Reims», коммуна входит в communauté de
communes de la Grande Vallée de la Marne.

Egly-Ouriet (Ambonnay) на своём месте и не трогается.

Почему это чинится скриптом, а не руками
----------------------------------------
Ошибка родом из сидовых данных: те же имена лежат в списках, из которых
предполагается выращивать профили производителей. Переносить надо ровно тот
блок разметки, что есть, не переписывая заметку, — иначе к географической
ошибке добавится редакторская.

Заодно: «Pierre Peters» на /le-mesnil-sur-oger/ и «Pierre Péters» на
/cote-des-blancs/ — одно хозяйство. Приводим к написанию с диакритикой, как
на сайте самого хозяйства.

    python scripts/fix_grower_regions.py --dry-run
    python scripts/fix_grower_regions.py
"""

import argparse
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
TERROIR = RACINE / "en" / "terroir"

# кого переносим: имя -> (откуда, куда)
DEMENAGEMENTS = {
    "Pierre Gimonnet": ("montagne-de-reims", "cote-des-blancs"),
    # В разметке имя записано живым UTF-8, а не сущностью — ключ должен
    # совпадать байт в байт, иначе блок молча не находится.
    "Marc Hébrart": ("montagne-de-reims", "vallee-de-la-marne"),
}

# Фраза, утверждающая принадлежность к субрегиону, из которого мы уезжаем.
# Оставить её на странице Кот-де-Блан значило бы перевезти ошибку с собой.
RECRITURES = {
    "Pierre Gimonnet": (
        "Rare Montagne de Reims producer focusing entirely on estate fruit from Cuis",
        "Premier cru house at Cuis, at the northern end of the C&ocirc;te des Blancs, "
        "working entirely from estate fruit"),
}

ORTHOGRAPHE = [("Pierre Peters", "Pierre P&eacute;ters")]

RE_ITEM = re.compile(r'[ \t]*<div class="grower-item fade" style="--d:[^"]*">.*?</div>\s*\n',
                     re.S)
RE_NOM = re.compile(r'grower-name">(.*?)</span>', re.S)


def items(html: str) -> list:
    return RE_ITEM.findall(html)


def nom_de(bloc: str) -> str:
    m = RE_NOM.search(bloc)
    return re.sub(r"\s*\(.*\)\s*$", "", m.group(1)).strip() if m else ""


def renumeroter(html: str) -> str:
    """Задержки анимации идут 0.1, 0.2, 0.3 — после переноса пересчитываем."""
    n = [0]

    def f(m):
        n[0] += 1
        # Единица обязательна: --d подставляется в animation-delay, и голое
        # число там невалидно — анимация просто не запустится.
        return re.sub(r'--d:[^"]*', f"--d:{0.1 * n[0]:.1f}s", m.group(0))
    return RE_ITEM.sub(f, html)


def main() -> int:
    ap = argparse.ArgumentParser(description="Виноделы — по своим субрегионам")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    pages = {p.parent.name: p.read_text(encoding="utf-8")
             for p in TERROIR.glob("*/index.html")}
    journal = []

    for nom, (depuis, vers) in DEMENAGEMENTS.items():
        src = pages.get(depuis)
        bloc = next((b for b in items(src) if nom_de(b) == nom), None)
        if bloc is None:
            print(f"ПРОПУСК {nom}: не найден на {depuis}")
            continue
        if nom in RECRITURES:
            avant, apres = RECRITURES[nom]
            if avant not in bloc:
                print(f"ПРОПУСК {nom}: формулировка изменилась, правьте вручную")
                continue
            bloc = bloc.replace(avant, apres)
            journal.append(f"    формулировка: «{avant[:46]}…» -> «{apres[:46]}…»")
        pages[depuis] = pages[depuis].replace(
            next(b for b in items(src) if nom_de(b) == nom), "", 1)
        # вставляем последним в целевой список
        cible = pages[vers]
        dernier = items(cible)[-1]
        pages[vers] = cible.replace(dernier, dernier + bloc, 1)
        journal.append(f"  {nom}: {depuis} -> {vers}")

    for avant, apres in ORTHOGRAPHE:
        for nom, html in pages.items():
            if f'grower-name">{avant}<' in html:
                pages[nom] = html.replace(f'grower-name">{avant}<',
                                          f'grower-name">{apres}<')
                journal.append(f"  написание: {avant} -> {apres} (на {nom})")

    for nom in pages:
        pages[nom] = renumeroter(pages[nom])

    print("\n".join(journal) or "нечего менять")
    print()
    for nom, html in sorted(pages.items()):
        p = TERROIR / nom / "index.html"
        avant = p.read_text(encoding="utf-8")
        if html == avant:
            continue
        n = len(items(html))
        print(f"  {nom}: записей в списке {len(items(avant))} -> {n}")
        if len(html) < len(avant) * 0.9:
            print(f"    ПРОПУЩЕНО: файл сократился больше чем на 10 %")
            continue
        if not args.dry_run:
            p.write_text(html, encoding="utf-8")

    if args.dry_run:
        print("\n--dry-run: ничего не записано.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
