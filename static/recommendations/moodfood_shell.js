(function () {
    'use strict';

    var page = document.querySelector('[data-moodfood-shell]');
    if (!page) return;

    function themeForHour(hour) {
        if (hour >= 6 && hour < 11) return 'morning';
        if (hour < 17) return 'afternoon';
        if (hour < 19) return 'evening';
        return 'night';
    }

    page.setAttribute('data-theme', themeForHour(new Date().getHours()));

    var menuButton = document.getElementById('moodfood-menu-button');
    var navActions = document.getElementById('moodfood-nav-actions');
    if (!menuButton || !navActions) return;

    function closeMenu() {
        navActions.classList.remove('is-open');
        menuButton.setAttribute('aria-expanded', 'false');
    }

    menuButton.addEventListener('click', function () {
        var isOpen = navActions.classList.toggle('is-open');
        menuButton.setAttribute('aria-expanded', String(isOpen));
    });

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && navActions.classList.contains('is-open')) {
            closeMenu();
            menuButton.focus();
        }
    });

    document.addEventListener('click', function (event) {
        if (!navActions.classList.contains('is-open')) return;
        if (navActions.contains(event.target) || menuButton.contains(event.target)) return;
        closeMenu();
    });
}());
