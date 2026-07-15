(function () {
    'use strict';

    var page = document.getElementById('moodfood-page');
    if (!page) {
        return;
    }

    var themeCopy = {
        morning: {
            label: 'GOOD MORNING',
            greeting: 'Good Morning',
            icon: '☀',
            subtitle: '今天想吃什麼呢？'
        },
        afternoon: {
            label: 'GOOD AFTERNOON',
            greeting: 'Good Afternoon',
            icon: '☁',
            subtitle: '來點美食療癒一下吧！'
        },
        evening: {
            label: 'GOOD EVENING',
            greeting: 'Good Evening',
            icon: '◒',
            subtitle: '夕陽無限好，晚餐吃什麼？'
        },
        night: {
            label: 'GOOD NIGHT',
            greeting: 'Good Night',
            icon: '☾',
            subtitle: '夜深了，來點暖心的食物吧。'
        }
    };

    var username = document.getElementById('live-app').getAttribute('data-username') || '你';
    var label = document.getElementById('moodfood-time-label');
    var greeting = document.getElementById('moodfood-greeting');
    var subtitle = document.getElementById('moodfood-subtitle');
    var heroImage = document.getElementById('moodfood-hero-image');
    var chips = Array.prototype.slice.call(document.querySelectorAll('.timebar-chip'));

    function setTheme(theme) {
        var copy = themeCopy[theme];
        if (!copy) {
            return;
        }

        page.setAttribute('data-theme', theme);
        if (heroImage) {
            heroImage.src = heroImage.getAttribute('data-' + theme + '-src');
        }
        label.textContent = copy.label;
        greeting.innerHTML = copy.greeting + '<br>' + escapeHtml(username) + ' <i>' + copy.icon + '</i>';
        subtitle.textContent = copy.subtitle;
        chips.forEach(function (chip) {
            chip.classList.toggle('is-active', chip.getAttribute('data-theme') === theme);
        });
    }

    function escapeHtml(value) {
        var temp = document.createElement('span');
        temp.textContent = value;
        return temp.innerHTML;
    }

    function themeForHour(hour) {
        if (hour >= 6 && hour < 11) {
            return 'morning';
        }
        if (hour < 17) {
            return 'afternoon';
        }
        if (hour < 19) {
            return 'evening';
        }
        return 'night';
    }

    chips.forEach(function (chip) {
        chip.addEventListener('click', function () {
            setTheme(chip.getAttribute('data-theme'));
        });
    });

    if (heroImage) {
        ['morning', 'afternoon', 'evening', 'night'].forEach(function (theme) {
            var image = new Image();
            image.src = heroImage.getAttribute('data-' + theme + '-src');
        });
    }
    setTheme(themeForHour(new Date().getHours()));

    var stageOrder = ['home', 'profile', 'query', 'results'];
    var stageElements = stageOrder.map(function (name) {
        return document.getElementById('live-step-' + name);
    }).filter(Boolean);
    var progressItems = Array.prototype.slice.call(document.querySelectorAll('.moodfood-progress li'));
    var progressFill = document.getElementById('moodfood-progress-fill');

    function refreshProgress() {
        var activeIndex = stageElements.findIndex(function (stage) {
            return !stage.hidden;
        });
        activeIndex = activeIndex < 0 ? 0 : activeIndex;

        progressItems.forEach(function (item, index) {
            item.classList.toggle('is-current', index === activeIndex);
            item.classList.toggle('is-complete', index < activeIndex);
            if (index === activeIndex) {
                item.setAttribute('aria-current', 'step');
            } else {
                item.removeAttribute('aria-current');
            }
        });
        progressFill.style.width = (activeIndex / (stageOrder.length - 1)) * 100 + '%';
    }

    var stageObserver = new MutationObserver(refreshProgress);
    stageElements.forEach(function (stage) {
        stageObserver.observe(stage, { attributes: true, attributeFilter: ['hidden'] });
    });
    refreshProgress();

    var menuButton = document.getElementById('moodfood-menu-button');
    var bottomMenuButton = document.getElementById('moodfood-bottom-menu');
    var navActions = document.getElementById('moodfood-nav-actions');
    menuButton.addEventListener('click', function () {
        var isOpen = navActions.classList.toggle('is-open');
        menuButton.setAttribute('aria-expanded', String(isOpen));
    });

    if (bottomMenuButton) {
        bottomMenuButton.addEventListener('click', function () {
            window.scrollTo({ top: 0, behavior: 'smooth' });
            if (!navActions.classList.contains('is-open')) {
                menuButton.click();
            }
        });
    }

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && navActions.classList.contains('is-open')) {
            navActions.classList.remove('is-open');
            menuButton.setAttribute('aria-expanded', 'false');
            menuButton.focus();
        }
    });
}());
