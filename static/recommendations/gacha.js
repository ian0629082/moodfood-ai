// 命運扭蛋機：首頁入口按鈕 → 全螢幕彈窗 → 轉動抽選 5 公里內營業中的餐廳。
// 每日次數由後端控管；排除類別勾選記在 localStorage。
(function () {
    var overlay = document.getElementById('gacha-overlay');
    var openBtn = document.getElementById('gacha-open-btn');
    if (!overlay || !openBtn) return;

    var STATUS_URL = overlay.getAttribute('data-status-url');
    var DRAW_URL = overlay.getAttribute('data-draw-url');
    var LOG_SELECTION_URL = overlay.getAttribute('data-log-selection-url');
    var FAVORITE_TOGGLE_URL = overlay.getAttribute('data-favorite-toggle-url');
    var CSRF_TOKEN = document.querySelector('#live-csrf-form [name=csrfmiddlewaretoken]').value;

    var liveApp = document.getElementById('live-app');
    var username = (liveApp && liveApp.getAttribute('data-username')) || 'anonymous';
    var STORAGE_KEY = 'dining-helper.gacha.exclude.' + username;

    var machine = document.getElementById('gacha-machine');
    var eggBtn = document.getElementById('gacha-egg-btn');
    var spinBtn = document.getElementById('gacha-spin-btn');
    var messageEl = document.getElementById('gacha-message');
    var remainingEl = document.getElementById('gacha-remaining');
    var chipsEl = document.getElementById('gacha-chips');
    var resultEl = document.getElementById('gacha-result');
    var filtersEl = document.getElementById('gacha-filters');

    var EGG_COLORS = ['#e8927c', '#e7bd5f', '#8fb98b', '#9db8d9', '#c9a3c7'];
    var MIN_SPIN_MS = 2200;

    var remaining = null;
    var pendingRestaurant = null;
    var spinning = false;
    var statusLoaded = false;

    function escapeHtml(value) {
        return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
        });
    }

    function parseJsonResponse(response) {
        return response.json().then(function (data) {
            if (!response.ok) {
                var error = new Error((data && data.error) || '操作失敗，請稍後再試');
                error.status = response.status;
                error.remaining = data && data.remaining;
                throw error;
            }
            return data;
        });
    }

    function setMessage(text, kind) {
        if (!text) {
            messageEl.hidden = true;
            return;
        }
        messageEl.hidden = false;
        messageEl.className = 'gacha-message' + (kind ? ' gacha-message-' + kind : '');
        messageEl.textContent = text;
    }

    function setRemaining(value) {
        remaining = value;
        remainingEl.textContent = value == null ? '–' : value;
        if (value !== null && value <= 0 && !spinning) {
            spinBtn.disabled = true;
            spinBtn.querySelector('span').textContent = '今天抽完了，明天再來！';
        }
    }

    // ---- 排除類別 chips ----

    function loadExcludeKeys() {
        try {
            var saved = JSON.parse(window.localStorage.getItem(STORAGE_KEY));
            return Array.isArray(saved) ? saved : [];
        } catch (e) {
            return [];
        }
    }

    function saveExcludeKeys(keys) {
        try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify(keys));
        } catch (e) { /* localStorage 不可用時忽略 */ }
    }

    function selectedExcludeKeys() {
        return Array.prototype.map.call(
            chipsEl.querySelectorAll('.gacha-chip.is-selected'),
            function (chip) { return chip.getAttribute('data-key'); }
        );
    }

    function renderChips(options) {
        var saved = loadExcludeKeys();
        chipsEl.innerHTML = '';
        options.forEach(function (option) {
            var chip = document.createElement('button');
            chip.type = 'button';
            chip.className = 'gacha-chip' + (saved.indexOf(option.key) >= 0 ? ' is-selected' : '');
            chip.setAttribute('data-key', option.key);
            chip.textContent = option.label;
            chip.addEventListener('click', function () {
                chip.classList.toggle('is-selected');
                saveExcludeKeys(selectedExcludeKeys());
            });
            chipsEl.appendChild(chip);
        });
    }

    // ---- 開關彈窗 ----

    function openOverlay() {
        overlay.hidden = false;
        document.body.classList.add('gacha-lock');
        if (!statusLoaded) {
            fetch(STATUS_URL, { headers: { 'X-CSRFToken': CSRF_TOKEN } })
                .then(parseJsonResponse)
                .then(function (data) {
                    statusLoaded = true;
                    renderChips(data.options || []);
                    setRemaining(data.remaining);
                })
                .catch(function () {
                    setMessage('無法載入扭蛋機狀態，請稍後再試。', 'failed');
                });
        }
    }

    function closeOverlay() {
        overlay.hidden = true;
        document.body.classList.remove('gacha-lock');
    }

    openBtn.addEventListener('click', openOverlay);
    document.getElementById('gacha-close-btn').addEventListener('click', closeOverlay);
    overlay.addEventListener('click', function (event) {
        if (event.target === overlay) closeOverlay();
    });
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && !overlay.hidden) closeOverlay();
    });

    // ---- 定位 ----

    function getLocation() {
        return new Promise(function (resolve, reject) {
            if (!navigator.geolocation) {
                reject(new Error('這個瀏覽器不支援定位功能，無法使用扭蛋機。'));
                return;
            }
            navigator.geolocation.getCurrentPosition(
                function (pos) {
                    resolve({ lat: pos.coords.latitude, lng: pos.coords.longitude });
                },
                function () {
                    reject(new Error('無法取得你的位置授權，扭蛋機需要定位權限才能找附近餐廳。'));
                },
                { timeout: 10000 }
            );
        });
    }

    // ---- 轉動與抽選 ----

    function wait(ms) {
        return new Promise(function (resolve) { setTimeout(resolve, ms); });
    }

    function startSpinAnimation() {
        machine.classList.add('is-spinning');
    }

    function stopSpinAnimation() {
        machine.classList.remove('is-spinning');
    }

    function dropEgg() {
        var color = EGG_COLORS[Math.floor(Math.random() * EGG_COLORS.length)];
        eggBtn.style.setProperty('--egg-color', color);
        eggBtn.classList.remove('is-open');
        eggBtn.hidden = false;
        eggBtn.classList.remove('is-dropping');
        void eggBtn.offsetWidth; // 重新觸發掉落動畫
        eggBtn.classList.add('is-dropping');
    }

    spinBtn.addEventListener('click', function () {
        if (spinning) return;
        spinning = true;
        setMessage('');
        resultEl.hidden = true;
        resultEl.innerHTML = '';
        eggBtn.hidden = true;
        spinBtn.disabled = true;
        spinBtn.querySelector('span').textContent = '命運轉動中…';

        getLocation()
            .then(function (location) {
                startSpinAnimation();
                var drawRequest = fetch(DRAW_URL, {
                    method: 'POST',
                    headers: { 'X-CSRFToken': CSRF_TOKEN, 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        lat: location.lat,
                        lng: location.lng,
                        exclude: selectedExcludeKeys(),
                    }),
                }).then(parseJsonResponse);
                return Promise.all([drawRequest, wait(MIN_SPIN_MS)]);
            })
            .then(function (results) {
                var data = results[0];
                spinning = false;
                stopSpinAnimation();
                pendingRestaurant = data.restaurant;
                setRemaining(data.remaining);
                spinBtn.hidden = true;
                dropEgg();
            })
            .catch(function (error) {
                spinning = false;
                stopSpinAnimation();
                spinBtn.disabled = false;
                spinBtn.querySelector('span').textContent = '轉一下！🎰';
                if (typeof error.remaining === 'number') setRemaining(error.remaining);
                if (error.status === 429) {
                    setRemaining(0);
                    setMessage(error.message, 'failed');
                } else {
                    setMessage(error.message || '扭蛋失敗，請稍後再試。', 'failed');
                }
            });
    });

    // ---- 開蛋與結果卡片 ----

    eggBtn.addEventListener('click', function () {
        if (!pendingRestaurant || eggBtn.classList.contains('is-open')) return;
        eggBtn.classList.add('is-open');
        var restaurant = pendingRestaurant;
        pendingRestaurant = null;
        wait(650).then(function () {
            eggBtn.hidden = true;
            renderResult(restaurant);
        });
    });

    function priceText(level) {
        return level ? '＄'.repeat(level) : '';
    }

    function renderResult(r) {
        var photoHtml = r.photoUrl
            ? '<img src="' + escapeHtml(r.photoUrl) + '" alt="" class="gacha-result-photo" loading="lazy">'
            : '<div class="gacha-result-photo gacha-result-photo-empty">沒有商家照片</div>';
        var pills = [];
        if (r.category) pills.push('<span class="live-pill">' + escapeHtml(r.category) + '</span>');
        if (r.rating) pills.push('<span class="live-pill">★ ' + escapeHtml(r.rating) + '</span>');
        if (r.priceLevel) pills.push('<span class="live-pill">' + priceText(r.priceLevel) + '</span>');
        if (r.distanceKm != null) pills.push('<span class="live-pill">' + escapeHtml(r.distanceKm) + ' km</span>');

        resultEl.innerHTML =
            '<p class="gacha-result-kicker">🎉 命運選中了</p>' +
            '<div class="gacha-result-card">' +
            photoHtml +
            '<div class="gacha-result-body">' +
            '<h3>' + escapeHtml(r.name) + '</h3>' +
            '<div class="gacha-result-meta">' + pills.join('') + '</div>' +
            '<p class="gacha-result-address">' + escapeHtml(r.address) + '</p>' +
            '<div class="gacha-result-actions">' +
            '<button type="button" class="live-btn live-btn-dark gacha-nav-btn">開始導航</button>' +
            '<button type="button" class="live-btn live-btn-light gacha-fav-btn">' + (r.isFavorite ? '♥ 已收藏' : '♡ 加入收藏') + '</button>' +
            '</div>' +
            '</div>' +
            '</div>' +
            '<button type="button" class="live-btn live-btn-light gacha-again-btn">再抽一次（今日剩 ' + remaining + ' 次）</button>';
        resultEl.hidden = false;

        // 抽中且按了導航才記錄用餐（之後會出現在「最近選過的餐廳」邀請評分）
        resultEl.querySelector('.gacha-nav-btn').addEventListener('click', function () {
            fetch(LOG_SELECTION_URL, {
                method: 'POST',
                headers: { 'X-CSRFToken': CSRF_TOKEN, 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    restaurant: {
                        placeId: r.placeId,
                        name: r.name,
                        address: r.address,
                        lat: r.lat,
                        lng: r.lng,
                        category: r.category,
                        photoUrl: r.photoUrl,
                        navigationUrl: r.navigationUrl,
                    },
                    mood: '',
                    motivation: '',
                }),
            }).catch(function () { /* 記錄失敗不擋導航 */ });
            window.open(r.navigationUrl, '_blank', 'noopener');
        });

        var favBtn = resultEl.querySelector('.gacha-fav-btn');
        favBtn.addEventListener('click', function () {
            favBtn.disabled = true;
            fetch(FAVORITE_TOGGLE_URL, {
                method: 'POST',
                headers: { 'X-CSRFToken': CSRF_TOKEN, 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    placeId: r.placeId,
                    name: r.name,
                    address: r.address,
                    lat: r.lat,
                    lng: r.lng,
                    rating: r.rating,
                    priceLevel: r.priceLevel,
                    category: r.category,
                    photoUrl: r.photoUrl,
                    navigationUrl: r.navigationUrl,
                }),
            })
                .then(parseJsonResponse)
                .then(function (data) {
                    favBtn.disabled = false;
                    favBtn.textContent = data.isFavorite ? '♥ 已收藏' : '♡ 加入收藏';
                })
                .catch(function () {
                    favBtn.disabled = false;
                });
        });

        var againBtn = resultEl.querySelector('.gacha-again-btn');
        if (remaining !== null && remaining <= 0) {
            againBtn.disabled = true;
            againBtn.textContent = '今天抽完了，明天再來！';
        }
        againBtn.addEventListener('click', function () {
            resultEl.hidden = true;
            resultEl.innerHTML = '';
            spinBtn.hidden = false;
            spinBtn.disabled = false;
            spinBtn.querySelector('span').textContent = '轉一下！🎰';
            spinBtn.click();
        });
    }
})();
