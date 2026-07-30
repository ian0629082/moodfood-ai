(function () {
    'use strict';

    var overlay = document.getElementById('onboarding-overlay');
    if (!overlay) {
        return;
    }

    var openBtn = document.getElementById('onboarding-open-btn');
    var closeBtn = document.getElementById('onboarding-close-btn');
    var image = document.getElementById('onboarding-image');
    var scroll = overlay.querySelector('.onboarding-scroll');
    var SEEN_KEY = 'moodfood_onboarding_seen';

    function markSeen() {
        try {
            localStorage.setItem(SEEN_KEY, '1');
        } catch (err) {
            /* localStorage 不可用時略過，不影響開關 */
        }
    }

    function hasSeen() {
        try {
            return localStorage.getItem(SEEN_KEY) === '1';
        } catch (err) {
            return false;
        }
    }

    function loadImage() {
        // 只有真正打開時才載入長圖，避免拖慢首頁
        if (image && !image.getAttribute('src') && image.dataset.src) {
            image.setAttribute('src', image.dataset.src);
        }
    }

    function openOverlay() {
        loadImage();
        overlay.hidden = false;
        document.body.classList.add('onboarding-lock');
        if (scroll) {
            scroll.scrollTop = 0;
        }
        if (closeBtn) {
            closeBtn.focus();
        }
    }

    function closeOverlay() {
        overlay.hidden = true;
        document.body.classList.remove('onboarding-lock');
        markSeen();
        if (openBtn) {
            openBtn.focus();
        }
    }

    if (openBtn) {
        openBtn.addEventListener('click', openOverlay);
    }
    if (closeBtn) {
        closeBtn.addEventListener('click', closeOverlay);
    }

    // 點擊背景遮罩也可關閉
    overlay.addEventListener('click', function (event) {
        if (event.target === overlay) {
            closeOverlay();
        }
    });

    // Esc 關閉
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && !overlay.hidden) {
            closeOverlay();
        }
    });

    // 註冊完成導回首頁時帶 ?welcome=1 → 自動彈一次（localStorage 當保險，避免重整再彈）
    try {
        var params = new URLSearchParams(window.location.search);
        if (params.get('welcome') === '1') {
            if (!hasSeen()) {
                openOverlay();
            }
            // 清掉網址參數，重整 / 上一頁都不會再彈
            params.delete('welcome');
            var query = params.toString();
            var url = window.location.pathname + (query ? '?' + query : '') + window.location.hash;
            window.history.replaceState({}, document.title, url);
        }
    } catch (err) {
        /* 舊瀏覽器無 URLSearchParams 時略過自動彈出，手動入口仍可用 */
    }
})();
