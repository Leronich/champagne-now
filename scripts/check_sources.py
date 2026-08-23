"""
scripts/check_sources.py
Ворота для категории «конкретный исторический факт».

Зачем отдельные ворота
----------------------
Обычная статья — синтез: она пересказывает известное, и проверять её достаточно
через check_numbers (величины) и check_coherence (непротиворечивость). Статья
этой категории устроена иначе: вся её ценность в ОДНОМ утверждении о конкретном
месте и конкретной дате. Если утверждение не подкреплено, страницы нет — есть
правдоподобный текст, а это ровно то, чего фактчек и должен не пропускать.

Почему не в reference_values.json
---------------------------------
Напрашивалось завести там verify_todo на каждую дату. Но _meta.principe этого
файла говорит прямо: «Литеральные факты — миллезимы, цены, даты основания домов,
имена шеф-де-кав — сюда не попадают: их ничто не связывает вычислением, а попытка
покрыть их раздула бы таблицу до неуправляемого размера и заблокировала бы всё».
Исторические даты — ровно такие литеральные факты. Класть их туда значило бы
сломать таблицу порогов ради чужой задачи.

Поэтому источники живут В САМОЙ СТРАНИЦЕ, в блоке .fact-sources, а этот скрипт
проверяет, что блок есть и заполнен по форме. Реестр не нужен: страница носит
своё обоснование с собой, и правка текста не может разойтись с реестром.

Что проверяется
---------------
Страница считается страницей категории, если несёт <article data-type="record">.
Для неё требуется:
  * блок .fact-sources;
  * не менее 2 записей .fs-item — один источник это не подтверждение, а пересказ;
  * в каждой записи названная работа (.fs-work) и год (.fs-year);
  * год источника не позже сегодняшнего и не раньше 1800;
  * каждый год, названный в тексте статьи, попадает в диапазон, покрытый
    источниками, ИЛИ перечислен в data-years-ok (для общеизвестных дат вроде
    1914–1918, которые незачем подтверждать отдельно).

    python scripts/check_sources.py
    python scripts/check_sources.py --strict   # ненулевой код возврата при жалобах
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

from check_numbers import html_text                      # noqa: E402

MIN_SOURCES = 2
ANNEE_MIN = 1800
ANNEE_MAX = date.today().year

RE_TYPE = re.compile(r'<article[^>]*data-type="record"', re.I)
RE_BLOC = re.compile(r'<div class="fact-sources".*?</div>\s*</div>|'
                     r'<section class="fact-sources".*?</section>', re.S)
RE_ITEM = re.compile(r'<li class="fs-item".*?</li>', re.S)
RE_WORK = re.compile(r'<span class="fs-work">(.*?)</span>', re.S)
RE_YEAR = re.compile(r'<span class="fs-year">(.*?)</span>', re.S)
RE_CORPS = re.compile(r'<article[^>]*>(.*?)</article>', re.S)
RE_OK = re.compile(r'data-years-ok="([^"]*)"')


def pages():
    for p in sorted(RACINE.rglob("index.html")):
        if ".wrangler" in p.parts or "tests" in p.parts:
            continue
        yield p


def annees_du_texte(html: str) -> set:
    corps = RE_CORPS.search(html)
    if not corps:
        return set()
    sans_sources = RE_BLOC.sub(" ", corps.group(1))
    texte = html_text(sans_sources)
    return {int(a) for a in re.findall(r"\b(1[5-9]\d\d|20[0-2]\d)\b", texte)}


def verifier(path: Path, html: str) -> list:
    plaintes = []
    bloc = RE_BLOC.search(html)
    if not bloc:
        return ["нет блока .fact-sources"]

    items = RE_ITEM.findall(bloc.group(0))
    if len(items) < MIN_SOURCES:
        plaintes.append(f"источников {len(items)}, нужно не меньше {MIN_SOURCES}")

    annees_src = set()
    for i, it in enumerate(items, 1):
        if not RE_WORK.search(it):
            plaintes.append(f"источник {i}: не назван (.fs-work)")
        m = RE_YEAR.search(it)
        if not m:
            plaintes.append(f"источник {i}: нет года (.fs-year)")
            continue
        ans = [int(a) for a in re.findall(r"\b(1[5-9]\d\d|20[0-2]\d)\b", m.group(1))]
        if not ans:
            plaintes.append(f"источник {i}: год не разобран — «{html_text(m.group(1))[:26]}»")
            continue
        for a in ans:
            if not (ANNEE_MIN <= a <= ANNEE_MAX):
                plaintes.append(f"источник {i}: год {a} вне {ANNEE_MIN}–{ANNEE_MAX}")
        annees_src.update(ans)

    # Год в тексте, который не покрыт ни одним источником и не объявлен известным.
    m = RE_OK.search(html)
    connus = {int(x) for x in re.findall(r"\d{4}", m.group(1))} if m else set()
    if annees_src:
        borne = max(annees_src)
        for a in sorted(annees_du_texte(html)):
            if a in connus or a <= borne:
                continue
            plaintes.append(f"год {a} в тексте новее всех источников (самый поздний {borne})")
    return plaintes


def main() -> int:
    ap = argparse.ArgumentParser(description="Источники исторических фактов")
    ap.add_argument("--strict", action="store_true",
                    help="ненулевой код возврата, если есть жалобы")
    args = ap.parse_args()

    trouvees, mauvaises = 0, 0
    for p in pages():
        html = p.read_text(encoding="utf-8", errors="replace")
        if not RE_TYPE.search(html):
            continue
        trouvees += 1
        nom = str(p.relative_to(RACINE)).replace("\\", "/")
        plaintes = verifier(p, html)
        if plaintes:
            mauvaises += 1
            print(f"{nom}")
            for c in plaintes:
                print(f"  ✗ {c}")
        else:
            print(f"{nom}\n  ✓ источники в порядке")

    print("=" * 74)
    print(f"страниц категории: {trouvees} | с замечаниями: {mauvaises}")
    if trouvees == 0:
        print("(ни одной страницы с data-type=\"record\" — категория ещё не начата)")
    return 1 if (args.strict and mauvaises) else 0


if __name__ == "__main__":
    sys.exit(main())
