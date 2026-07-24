// 「開始導航」用 window.open 帶乾淨字串開啟，避免 href 屬性中的 & 被實體化成
// &amp; 後，在部分行動裝置內建瀏覽器（如 LINE webview）交棒給 Google Maps App 時
// 參數名被讀成 amp;destination，導致目的地留白、不自動規劃路線。
(function () {
    'use strict';

    document.addEventListener('click', function (event) {
        var nav = event.target.closest('.live-btn-nav');
        if (!nav) return;
        // 讀 anchor 的 href 屬性（DOM property，已還原為乾淨的 &）；非 anchor 則退回 data 屬性。
        var url = nav.href || nav.getAttribute('data-nav-url');
        if (!url) return;
        event.preventDefault();
        window.open(url, '_blank', 'noopener');
    });
}());

(function () {
    'use strict';

    var page = document.querySelector('.moodfood-page');
    if (!page) return;

    function themeForHour(hour) {
        if (hour >= 6 && hour < 11) return 'morning';
        if (hour < 17) return 'afternoon';
        if (hour < 19) return 'evening';
        return 'night';
    }

    page.setAttribute('data-theme', themeForHour(new Date().getHours()));

    var accountButton = document.querySelector('[data-moodfood-account-open]');
    var accountDialog = document.getElementById('moodfood-account-dialog');
    if (!accountButton || !accountDialog) return;

    var closeButton = accountDialog.querySelector('[data-moodfood-account-close]');
    var clearPreferencesButton = accountDialog.querySelector('[data-moodfood-clear-preferences]');
    var status = accountDialog.querySelector('[data-moodfood-account-status]');

    function openAccountDialog() {
        accountButton.setAttribute('aria-expanded', 'true');
        accountButton.classList.add('is-current');
        if (typeof accountDialog.showModal === 'function') {
            accountDialog.showModal();
        } else {
            accountDialog.setAttribute('open', '');
        }
        if (closeButton) closeButton.focus();
    }

    function closeAccountDialog() {
        accountButton.setAttribute('aria-expanded', 'false');
        accountButton.classList.remove('is-current');
        if (typeof accountDialog.close === 'function') {
            accountDialog.close();
        } else {
            accountDialog.removeAttribute('open');
        }
        accountButton.focus();
    }

    accountButton.addEventListener('click', openAccountDialog);
    if (closeButton) closeButton.addEventListener('click', closeAccountDialog);

    accountDialog.addEventListener('cancel', function () {
        accountButton.setAttribute('aria-expanded', 'false');
        accountButton.classList.remove('is-current');
    });

    accountDialog.addEventListener('click', function (event) {
        if (event.target !== accountDialog) return;
        var bounds = accountDialog.getBoundingClientRect();
        var isInside = event.clientX >= bounds.left && event.clientX <= bounds.right &&
            event.clientY >= bounds.top && event.clientY <= bounds.bottom;
        if (!isInside) closeAccountDialog();
    });

    if (clearPreferencesButton) {
        clearPreferencesButton.addEventListener('click', function () {
            var shouldClear = window.confirm('確定要清除個人偏好設定嗎？');
            if (!shouldClear) return;

            var username = accountDialog.getAttribute('data-username') || '';
            window.localStorage.removeItem('dining-helper.profile.' + username);
            if (status) status.textContent = '個人偏好設定已清除。';

            if (document.getElementById('live-app')) {
                window.location.reload();
            }
        });
    }

}());
