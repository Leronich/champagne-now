"""Ворота источников: что они обязаны ловить и о чём обязаны молчать.

Половина файла — случаи, где сигнала быть НЕ должно. Ворота, которые ругаются
на верную страницу, отключают через неделю, и тогда категория остаётся вовсе
без проверки — хуже, чем если бы их не заводили.

Отдельно проверяется, что фикстуры не утекают на сайт. 23.08.2026 первый набор
фикстур этого файла попал в обход build_sitemap.py и был бы опубликован как
четыре живые страницы: обходчики исключали только .wrangler. Тест закрепляет
исключение, чтобы оно не отвалилось молча.

    python tests/test_check_sources.py
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from scripts.check_sources import verifier, RE_TYPE  # noqa: E402


def page(corps: str, attrs: str = 'data-type="record"') -> str:
    return f'<!doctype html><html><body><article class="art-body" {attrs}>' \
           f'<div class="art-body-inner">{corps}</div></article></body></html>'


BLOC_BON = '''
<div class="fact-sources"><span class="label">Sources</span>
<ul class="fs-list">
  <li class="fs-item"><span class="fs-work">Archives de la Marne</span>,
      <span class="fs-year">1911</span></li>
  <li class="fs-item"><span class="fs-work">Le Matin</span>,
      <span class="fs-year">12 avril 1911</span></li>
</ul></div>'''


# ── что ворота обязаны пропускать ───────────────────────────────────────────

def test_deux_sources_nommees_et_datees_passent():
    assert verifier(Path("x"), page("<p>En 1911 les vignerons.</p>" + BLOC_BON)) == []


def test_annee_egale_a_la_source_passe():
    """Год текста, совпадающий с годом источника, — норма, а не край."""
    assert verifier(Path("x"), page("<p>Avril 1911.</p>" + BLOC_BON)) == []


def test_annee_anterieure_aux_sources_passe():
    """Источник 1911 года вправе описывать события 1908-го."""
    assert verifier(Path("x"), page("<p>Le décret de 1908.</p>" + BLOC_BON)) == []


def test_annee_declaree_connue_ne_sonne_pas():
    html = page("<p>La guerre de 1914.</p>" + BLOC_BON,
                'data-type="record" data-years-ok="1914"')
    assert verifier(Path("x"), html) == []


def test_annee_dans_le_bloc_sources_ne_compte_pas_comme_texte():
    """Годы самих источников не должны обвинять страницу сами по себе."""
    assert verifier(Path("x"), page("<p>Sans date.</p>" + BLOC_BON)) == []


# ── что ворота обязаны ловить ───────────────────────────────────────────────

def test_bloc_absent():
    p = verifier(Path("x"), page("<p>En 1911 rien.</p>"))
    assert p and "нет блока" in p[0]


def test_une_seule_source_insuffisante():
    un = BLOC_BON.replace(
        '<li class="fs-item"><span class="fs-work">Le Matin</span>,\n'
        '      <span class="fs-year">12 avril 1911</span></li>', "")
    p = verifier(Path("x"), page("<p>1911.</p>" + un))
    assert any("источников 1" in x for x in p), p


def test_source_sans_nom():
    sans = BLOC_BON.replace('<span class="fs-work">Le Matin</span>', "Le Matin")
    p = verifier(Path("x"), page("<p>1911.</p>" + sans))
    assert any("не назван" in x for x in p), p


def test_source_sans_annee():
    sans = BLOC_BON.replace('<span class="fs-year">12 avril 1911</span>', "sans date")
    p = verifier(Path("x"), page("<p>1911.</p>" + sans))
    assert any("нет года" in x for x in p), p


def test_annee_du_texte_plus_recente_que_toutes_les_sources():
    p = verifier(Path("x"), page("<p>Et encore en 1994.</p>" + BLOC_BON))
    assert any("1994" in x for x in p), p


def test_annee_de_source_hors_bornes():
    vieux = BLOC_BON.replace('<span class="fs-year">1911</span>',
                             '<span class="fs-year">1650</span>')
    p = verifier(Path("x"), page("<p>1911.</p>" + vieux))
    assert any("вне" in x for x in p), p


# ── границы применения ──────────────────────────────────────────────────────

def test_page_ordinaire_hors_categorie():
    """Без data-type='record' страница воротам не подведомственна."""
    assert not RE_TYPE.search(page("<p>1911.</p>", attrs='class="x"'))


def test_fixtures_exclues_du_site():
    """tests/ не должен попадать ни в sitemap, ни под инжекторы."""
    from scripts.build_sitemap import pages as pages_sitemap
    fuites = [str(p) for p in pages_sitemap() if "tests" in Path(p).parts]
    assert fuites == [], fuites


if __name__ == "__main__":
    import traceback
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    ko = 0
    for name, fn in fns:
        try:
            fn()
            print(f"  ok   {name}")
        except AssertionError:
            ko += 1
            print(f"  СБОЙ {name}")
            traceback.print_exc(limit=2)
    print(f"\n{len(fns) - ko}/{len(fns)} проходят")
    sys.exit(1 if ko else 0)
