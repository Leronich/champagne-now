"""
scripts/demande_sujets.py
Поисковый спрос по кандидатам в темы — разовый замер для планирования.

Зачем
-----
23.08.2026 решено: второй ярус производительской рубрики пишем и ради выдачи
тоже, даже там, где ни 8wines, ни Winalist товара не дают. Как только
коммерческий крючок перестал быть критерием отбора, критерием становится
спрос — и его надо мерить, а не угадывать по репутации.

Замер разовый и в ежедневный пайплайн не встраивается: объёмы Google Ads
меняются месяцами, а не днями, и перезапрашивать их регулярно значит тратить
квоту на шум.

Что берём
---------
Google Ads search volume, en + fr, отдельно по странам: производитель ищется
по имени, и спрос у него разный в Британии и во Франции. Для деревень
спрашиваем и голое имя, и связку со словом champagne.

    python scripts/demande_sujets.py --dry-run   # показать запросы и цену
    python scripts/demande_sujets.py             # запросить и записать
    python scripts/demande_sujets.py --groupe villages
"""

import argparse
import json
import sys
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

from generate_banners import DEFAULT_ENV, load_env          # noqa: E402
from verify_references import _auth, solde                  # noqa: E402

URL = "https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live"
SORTIE = RACINE / "data" / "demande_sujets.json"

# Второй ярус: канон рекольтантов без товара и без брони. Именно их спрос
# и решает, писать ли о них.
CANON = [
    "Jacques Selosse", "Vilmart", "Chartogne-Taillet", "Bereche et Fils",
    "Ulysse Collin", "Cedric Bouchard", "Jerome Prevost", "Suenen",
    "Marguet", "Frederic Savart", "Emmanuel Brochet", "Vouette et Sorbee",
]
# Первый ярус: уже названы в наших текстах.
NOMMES = [
    "Pierre Peters", "Agrapart", "Larmandier-Bernier", "Egly-Ouriet",
    "Pierre Gimonnet", "Marc Hebrart", "Gatinois", "Rene Geoffroy",
    "Launois", "David Leclapart", "Francoise Bedel", "Jerome Dehours",
    "Henri Giraud", "Drappier", "Fleury champagne", "Alexandre Bonnet",
    "AR Lenoble", "Benoit Lahaye",
]
# 17 grand cru — кандидаты в деревенскую серию.
VILLAGES = [
    "Ambonnay", "Avize", "Ay champagne", "Beaumont-sur-Vesle", "Bouzy",
    "Chouilly", "Cramant", "Louvois champagne", "Mailly champagne",
    "Le Mesnil-sur-Oger", "Oger", "Oiry", "Puisieulx", "Sillery",
    "Tours-sur-Marne", "Verzenay", "Verzy",
]
GROUPES = {"canon": CANON, "nommes": NOMMES, "villages": VILLAGES}

# location_code: 2826 Великобритания, 2840 США, 2250 Франция
MARCHES = [("en", 2826, "UK"), ("en", 2840, "US"), ("fr", 2250, "FR")]


def demander(auth: str, mots: list, langue: str, lieu: int) -> tuple:
    corps = [{"language_code": langue, "location_code": lieu,
              "keywords": mots, "search_partners": False}]
    r = requests.post(URL, timeout=120,
                      headers={"Authorization": f"Basic {auth}",
                               "Content-Type": "application/json"},
                      data=json.dumps(corps))
    d = r.json()
    if r.status_code != 200 or d.get("status_code") != 20000:
        raise RuntimeError(f"DataForSEO {r.status_code}: {d.get('status_message')}")
    out = {}
    for t in d.get("tasks") or []:
        for res in t.get("result") or []:
            out[res.get("keyword")] = res.get("search_volume")
    return out, float(d.get("cost") or 0)


def main() -> int:
    ap = argparse.ArgumentParser(description="Спрос по кандидатам в темы")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--groupe", default="", choices=[""] + list(GROUPES))
    args = ap.parse_args()

    groupes = {args.groupe: GROUPES[args.groupe]} if args.groupe else GROUPES
    total_mots = sum(len(v) for v in groupes.values())
    print(f"групп: {len(groupes)} | ключей: {total_mots} | рынков: {len(MARCHES)}")
    for nom, mots in groupes.items():
        print(f"  {nom}: {len(mots)}")
    if args.dry_run:
        print(f"\n--dry-run: запросов было бы {len(groupes) * len(MARCHES)}, "
              f"ничего не потрачено.")
        return 0

    env = load_env(DEFAULT_ENV)
    auth = _auth(env)
    avant = solde(auth)
    print(f"баланс до: {avant:.4f} USD\n")

    resultat, cout = {}, 0.0
    for nom, mots in groupes.items():
        resultat.setdefault(nom, {})
        for langue, lieu, marche in MARCHES:
            vals, c = demander(auth, mots, langue, lieu)
            cout += c
            for k, v in vals.items():
                resultat[nom].setdefault(k, {})[marche] = v
            print(f"  {nom} / {marche}: получено {len(vals)}")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    ancien = json.loads(SORTIE.read_text(encoding="utf-8")) if SORTIE.exists() else {}
    ancien.update(resultat)
    SORTIE.write_text(json.dumps(ancien, ensure_ascii=False, indent=1, sort_keys=True),
                      encoding="utf-8")
    apres = solde(auth)
    print(f"\nпотрачено: {cout:.4f} USD | баланс: {apres:.4f}")
    print(f"записано: {SORTIE.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
