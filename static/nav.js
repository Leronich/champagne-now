/* nav.js — мобильное меню.
 *
 * Отдельным файлом, а не инлайном на каждой странице: функция одна на 132
 * страницы, и правка в одном месте лучше, чем 132 расхождения. По той же
 * причине здесь нет onclick в разметке — обработчик вешается по классу, и
 * добавить кнопку на новую страницу можно, ничего не зная про JS.
 */
(function () {
  "use strict";

  function overlay() { return document.getElementById("navOverlay"); }

  // Элемент, с которого меню открыли: туда же вернётся фокус.
  var retour = null;

  // Пока меню открыто, остальная страница не доступна ни табуляции, ни
  // скринридеру. inert вместо ручной ловушки фокуса.
  function isoler(o, actif) {
    Array.prototype.forEach.call(document.body.children, function (el) {
      if (el !== o && el.tagName !== "SCRIPT") el.inert = actif;
    });
  }

  function basculer(force) {
    var o = overlay();
    if (!o) return;
    var etait = o.classList.contains("open");
    var ouvert = (force === undefined) ? !etait : force;
    // Без этой проверки каждый resize и pageshow снимал бы блокировку
    // прокрутки, поставленную возрастной проверкой.
    if (ouvert === etait) return;
    o.classList.toggle("open", ouvert);
    o.setAttribute("role", "dialog");
    o.setAttribute("aria-modal", "true");
    o.setAttribute("aria-label", "Menu");
    document.querySelectorAll(".nav-burger").forEach(function (b) {
      b.setAttribute("aria-expanded", ouvert ? "true" : "false");
    });
    isoler(o, ouvert);
    if (ouvert) {
      retour = document.activeElement;
      var x = o.querySelector(".nav-overlay-close");
      if (x) x.focus();
    } else if (retour && retour.focus) {
      retour.focus();
      retour = null;
    }
    // Фон не должен прокручиваться под открытым меню.
    document.body.style.overflow = ouvert ? "hidden" : "";
  }

  document.addEventListener("click", function (e) {
    if (e.target.closest(".nav-burger, .nav-overlay-close")) {
      e.preventDefault();
      basculer();
      return;
    }
    // Клик по ссылке внутри меню: уходим на страницу, но меню закрываем —
    // иначе при возврате назад оно осталось бы открытым.
    if (e.target.closest(".nav-overlay a")) basculer(false);
    // Клик по фону вне списка ссылок тоже закрывает.
    else if (e.target.classList.contains("nav-overlay")) basculer(false);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") basculer(false);
  });

  // Поворот экрана в альбом на планшете уводит нас за 640px, где оверлея нет:
  // если его не закрыть, страница останется с заблокированной прокруткой.
  window.addEventListener("resize", function () {
    if (window.innerWidth > 640) basculer(false);
  });

  // Открытым меню не должно пережить переход «назад» из кэша браузера.
  window.addEventListener("pageshow", function () { basculer(false); });
})();
