(function () {
    'use strict';

    var scriptEl = document.currentScript;
    var RECOMMEND_URL = scriptEl.getAttribute('data-recommend-url');
    var RECOMMEND_WIDEN_URL = scriptEl.getAttribute('data-recommend-widen-url');
    var FAVORITE_TOGGLE_URL = scriptEl.getAttribute('data-favorite-toggle-url');
    var LOG_SELECTION_URL = scriptEl.getAttribute('data-log-selection-url');
    var PENDING_RATINGS_URL = scriptEl.getAttribute('data-pending-ratings-url');
    var RATE_MEAL_URL = scriptEl.getAttribute('data-rate-meal-url');
    var MEAL_RECORDS_URL = scriptEl.getAttribute('data-meal-records-url');
    var SORRY_IMG_URL = document.getElementById('live-app').getAttribute('data-sorry-img');
    var USERNAME = document.getElementById('live-app').getAttribute('data-username');
    var PHOTO_NOTE = document.body.getAttribute('data-photo-note');
    var PHOTO_NOTE_HTML = PHOTO_NOTE ? '<small class="photo-empty-note">' + escapeHtml(PHOTO_NOTE) + '</small>' : '';
    var PROFILE_STORAGE_KEY = 'dining-helper.profile.' + USERNAME;
    var CSRF_TOKEN = document.querySelector('#live-csrf-form [name=csrfmiddlewaretoken]').value;

    var DEFAULT_PROFILE = {
        age: null,
        gender: null,
        healthGoal: 'none',
        dietaryRestrictions: [],
        spicyLevel: 1,
        excludedPlaceIds: [],
    };

    function loadStoredProfile() {
        var raw = window.localStorage.getItem(PROFILE_STORAGE_KEY);
        if (!raw) return null;
        try {
            return Object.assign({}, DEFAULT_PROFILE, JSON.parse(raw));
        } catch (e) {
            return null;
        }
    }

    function saveStoredProfile(profile) {
        window.localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(profile));
    }

    var state = {
        location: null,
        profile: loadStoredProfile(),
        queryInput: null,
        round1: null,
        round2: null,
        selectedPlaceId: null,
    };

    var profileDraft = null;
    var queryDraft = { mood: null, motivation: null, priceLevel: 2, distanceKm: 2 };
    var homeLocation = null;
    var continueAfterLocation = false;

    function el(id) {
        return document.getElementById(id);
    }

    function showSweetAlert(options) {
        return window.Swal.fire(Object.assign({
            buttonsStyling: false,
            customClass: {
                container: 'dining-swal-container',
                popup: 'dining-swal-popup',
                title: 'dining-swal-title',
                htmlContainer: 'dining-swal-content',
                actions: 'dining-swal-actions',
                confirmButton: 'dining-swal-confirm',
                cancelButton: 'dining-swal-cancel',
            },
        }, options));
    }

    function escapeHtml(value) {
        var div = document.createElement('div');
        div.textContent = value === null || value === undefined ? '' : String(value);
        return div.innerHTML;
    }

    function priceText(level) {
        return {
            1: '約$150',
            2: '約$150~$600',
            3: '約$600~$1500',
            4: '約$1500以上',
        }[level] || '價位未提供';
    }

    function showStep(name) {
        document.querySelectorAll('.live-step').forEach(function (section) {
            section.hidden = true;
        });
        el('live-step-' + name).hidden = false;
    }

    function showError(message) {
        var errorEl = el('live-error');
        if (!message) {
            errorEl.hidden = true;
            errorEl.textContent = '';
            return;
        }
        errorEl.hidden = false;
        errorEl.textContent = message;
    }

    function showRecommendError(error) {
        if (error.status === 429) {
            showSweetAlert({
                icon: 'warning',
                title: '請稍候一下',
                text: error.message,
                confirmButtonText: '我知道了',
            });
            return;
        }
        showError(error.message || '發生未知錯誤');
    }

    function jsonHeaders() {
        return { 'Content-Type': 'application/json', 'X-CSRFToken': CSRF_TOKEN };
    }

    async function parseJsonResponse(response) {
        var data = await response.json().catch(function () {
            return {};
        });
        if (response.status === 429) {
            var rateLimitError = new Error(data.error || '請求過於頻繁，請稍後再試');
            rateLimitError.status = 429;
            throw rateLimitError;
        }
        if (!response.ok) {
            throw new Error(data.error || '推薦服務發生錯誤');
        }
        return data;
    }

    function setupSingleSelect(groupId, onChange) {
        var buttons = el(groupId).querySelectorAll('.live-toggle');
        buttons.forEach(function (btn) {
            btn.addEventListener('click', function () {
                buttons.forEach(function (b) {
                    b.classList.remove('live-toggle-selected');
                });
                btn.classList.add('live-toggle-selected');
                onChange(btn.getAttribute('data-value'));
            });
        });
    }

    // ---- Home step ----

    el('live-clear-btn').addEventListener('click', function () {
        showSweetAlert({
            icon: 'warning',
            title: '確定要重設偏好嗎？',
            text: '這將會清除您在此頁面的喜好選擇與暫存設定，需要重新輸入。',
            showCancelButton: true,
            confirmButtonText: '重設偏好',
            cancelButtonText: '先保留',
            focusCancel: true,
            reverseButtons: true,
        }).then(function (result) {
            if (!result.isConfirmed) return;
            window.localStorage.removeItem(PROFILE_STORAGE_KEY);
            window.location.reload();
        });
    });

    el('live-locate-btn').addEventListener('click', function () {
        var btn = this;
        var errorEl = el('live-location-error');
        var statusEl = el('live-location-status');
        errorEl.hidden = true;

        if (!navigator.geolocation) {
            continueAfterLocation = false;
            errorEl.hidden = false;
            errorEl.textContent = '這個瀏覽器不支援定位功能，無法使用本服務。';
            return;
        }

        btn.disabled = true;
        btn.setAttribute('aria-busy', 'true');
        statusEl.textContent = '定位中…';
        statusEl.hidden = false;
        navigator.geolocation.getCurrentPosition(
            function (pos) {
                homeLocation = { lat: pos.coords.latitude, lng: pos.coords.longitude };
                btn.hidden = true;
                btn.removeAttribute('aria-busy');
                statusEl.textContent = '已取得目前位置';
                statusEl.hidden = false;
                el('live-start-btn').disabled = false;
                if (continueAfterLocation) {
                    continueAfterLocation = false;
                    state.location = homeLocation;
                    showStep(state.profile ? 'query' : 'profile');
                }
            },
            function () {
                continueAfterLocation = false;
                btn.disabled = false;
                btn.removeAttribute('aria-busy');
                statusEl.hidden = true;
                errorEl.hidden = false;
                errorEl.textContent = '無法取得你的位置授權，這個功能需要定位權限才能使用。';
            }
        );
    });

    el('live-start-btn').addEventListener('click', function () {
        if (!homeLocation) {
            continueAfterLocation = true;
            el('live-locate-btn').click();
            return;
        }
        state.location = homeLocation;
        showStep(state.profile ? 'query' : 'profile');
    });

    // ---- Profile-setup step ----

    function resetProfileDraft() {
        profileDraft = JSON.parse(JSON.stringify(DEFAULT_PROFILE));
    }
    resetProfileDraft();

    el('live-profile-age').addEventListener('input', function (e) {
        var raw = e.target.value;
        var errorEl = el('live-age-error');
        if (!raw) {
            profileDraft.age = null;
            errorEl.hidden = true;
            return;
        }
        var value = Number(raw);
        if (value < 1 || value > 100) {
            errorEl.hidden = false;
            profileDraft.age = null;
            return;
        }
        errorEl.hidden = true;
        profileDraft.age = value;
    });
    el('live-profile-gender').addEventListener('change', function (e) {
        profileDraft.gender = e.target.value || null;
    });
    setupSingleSelect('live-health-goal-group', function (value) {
        profileDraft.healthGoal = value;
    });
    setupSingleSelect('live-spicy-group', function (value) {
        profileDraft.spicyLevel = Number(value);
    });
    function updateAllergyWarning() {
        var hasAllergy = profileDraft.dietaryRestrictions.indexOf('seafood_allergy') >= 0 ||
            profileDraft.dietaryRestrictions.indexOf('nut_allergy') >= 0;
        el('live-allergy-warning').hidden = !hasAllergy;
    }

    el('live-dietary-group').querySelectorAll('.live-toggle').forEach(function (btn) {
        var value = btn.getAttribute('data-value');
        var exclusiveGroup = btn.getAttribute('data-exclusive-group');

        if (exclusiveGroup) {
            btn.addEventListener('click', function () {
                var wasSelected = btn.classList.contains('live-toggle-selected');
                var groupButtons = el('live-dietary-group').querySelectorAll('[data-exclusive-group="' + exclusiveGroup + '"]');
                var groupValues = Array.prototype.map.call(groupButtons, function (b) {
                    return b.getAttribute('data-value');
                });
                groupButtons.forEach(function (b) {
                    b.classList.remove('live-toggle-selected');
                });
                profileDraft.dietaryRestrictions = profileDraft.dietaryRestrictions.filter(function (v) {
                    return groupValues.indexOf(v) === -1;
                });
                if (!wasSelected) {
                    btn.classList.add('live-toggle-selected');
                    profileDraft.dietaryRestrictions.push(value);
                }
                updateAllergyWarning();
            });
        } else {
            btn.addEventListener('click', function () {
                var selected = btn.classList.toggle('live-toggle-selected');
                if (selected) {
                    profileDraft.dietaryRestrictions.push(value);
                    if (value === 'seafood_allergy' || value === 'nut_allergy') {
                        showSweetAlert({
                            icon: 'info',
                            title: '飲食過敏提醒',
                            text: '本功能依您提供的設定，提供非醫療的餐廳選擇建議，點餐及享用美食請遵守專業醫療建議。',
                            confirmButtonText: '我已了解',
                        });
                    }
                } else {
                    profileDraft.dietaryRestrictions = profileDraft.dietaryRestrictions.filter(function (v) {
                        return v !== value;
                    });
                }
                updateAllergyWarning();
            });
        }
    });

    el('live-profile-form').addEventListener('submit', function (e) {
        e.preventDefault();
        state.profile = profileDraft;
        saveStoredProfile(profileDraft);
        showStep('query');
    });

    // ---- Query step ----

    function updateQuerySubmitEnabled() {
        var submit = el('live-query-submit');
        var ready = Boolean(queryDraft.mood && queryDraft.motivation);
        if (ready) {
            submit.removeAttribute('aria-describedby');
        } else {
            submit.setAttribute('aria-describedby', 'live-error');
        }
        submit.classList.toggle('is-incomplete', !ready);
    }
    setupSingleSelect('live-mood-group', function (value) {
        queryDraft.mood = value;
        updateQuerySubmitEnabled();
    });
    setupSingleSelect('live-motivation-group', function (value) {
        queryDraft.motivation = value;
        updateQuerySubmitEnabled();
    });
    setupSingleSelect('live-price-group', function (value) {
        queryDraft.priceLevel = Number(value);
    });
    el('live-distance-range').addEventListener('input', function (e) {
        queryDraft.distanceKm = Number(e.target.value);
        el('live-distance-label').textContent = '距離：' + queryDraft.distanceKm + ' 公里';
    });

    async function callRecommend(round, excludePlaceIds, tierQueries) {
        var response = await fetch(RECOMMEND_URL, {
            method: 'POST',
            headers: jsonHeaders(),
            body: JSON.stringify({
                lat: state.queryInput.lat,
                lng: state.queryInput.lng,
                distanceKm: state.queryInput.distanceKm,
                mood: state.queryInput.mood,
                motivation: state.queryInput.motivation,
                priceLevel: state.queryInput.priceLevel,
                profile: state.profile,
                round: round,
                excludePlaceIds: excludePlaceIds,
                tierQueries: tierQueries,
            }),
        });
        return parseJsonResponse(response);
    }

    el('live-query-submit').addEventListener('click', async function () {
        var btn = this;
        showError(null);
        if (!queryDraft.mood || !queryDraft.motivation) {
            var missingGroup = !queryDraft.mood ? el('live-mood-group') : el('live-motivation-group');
            await showSweetAlert({
                icon: 'warning',
                title: '還差一點就能開始推薦',
                text: '請先選擇現在的心情與用餐動機，再讓 AI 幫你推薦。',
                confirmButtonText: '去選擇',
            });
            missingGroup.scrollIntoView({ behavior: 'smooth', block: 'center' });
            missingGroup.querySelector('button').focus();
            return;
        }
        btn.disabled = true;
        el('live-loading-results').hidden = false;

        state.queryInput = {
            mood: queryDraft.mood,
            motivation: queryDraft.motivation,
            priceLevel: queryDraft.priceLevel,
            distanceKm: queryDraft.distanceKm,
            lat: state.location.lat,
            lng: state.location.lng,
        };
        state.round1 = null;
        state.round2 = null;
        state.selectedPlaceId = null;

        try {
            var result = await callRecommend(1, []);
            state.round1 = result;
            showStep('results');
            renderResults();
            window.scrollTo({ top: 0 });
        } catch (error) {
            showRecommendError(error);
        } finally {
            btn.disabled = false;
            el('live-loading-results').hidden = true;
        }
    });

    // ---- Results step ----

    function updateFavoriteState(placeId, isFavorite) {
        [state.round1, state.round2].forEach(function (result) {
            if (!result || !result.restaurants) return;
            result.restaurants.forEach(function (restaurant) {
                if (restaurant.placeId === placeId) {
                    restaurant.isFavorite = isFavorite;
                }
            });
        });
    }

    async function toggleFavorite(restaurant, btn) {
        btn.disabled = true;
        showError(null);
        try {
            var response = await fetch(FAVORITE_TOGGLE_URL, {
                method: 'POST',
                headers: jsonHeaders(),
                body: JSON.stringify({ restaurant: restaurant }),
            });
            var data = await parseJsonResponse(response);
            updateFavoriteState(data.placeId, data.isFavorite);
            renderResults();
        } catch (error) {
            showError(error.message || '收藏功能發生錯誤');
        } finally {
            btn.disabled = false;
        }
    }

    function renderExternalLinks(links) {
        if (!links) return '';

        var items = [
            { href: links.googleMapsOrder, label: '查看外送／點餐' },
            { href: links.reservationSearch, label: '查詢訂位' },
        ].filter(function (item) {
            return item.href;
        });

        if (items.length === 0) return '';

        return '<div class="live-external-links">' + items.map(function (item) {
            return '<a href="' + escapeHtml(item.href) + '" target="_blank" rel="noopener noreferrer" class="live-external-link">' + escapeHtml(item.label) + '</a>';
        }).join('') + '</div>';
    }

    function renderRestaurantList(containerEl, restaurants) {
        containerEl.innerHTML = '';

        if (restaurants.length === 0) {
            var empty = document.createElement('div');
            empty.className = 'live-empty-state';
            empty.innerHTML = '<img src="' + SORRY_IMG_URL + '" alt="" class="live-sorry-img">';
            containerEl.appendChild(empty);
            return;
        }

        restaurants.forEach(function (r) {
            var card = document.createElement('div');
            card.className = 'live-card';

            var photoHtml = r.photoUrl
                ? '<img src="' + escapeHtml(r.photoUrl) + '" alt="" class="live-card-photo" loading="lazy">'
                : '<div class="live-card-photo live-card-photo-empty">沒有商家照片' + PHOTO_NOTE_HTML + '</div>';
            var priceDisplay = priceText(r.priceLevel);
            var categoryHtml = r.category ? '<span class="live-pill">' + escapeHtml(r.category) + '</span>' : '';
            var openNowHtml = '<span class="live-pill live-pill-open">營業中</span>';
            var reasonHtml = r.reason
                ? '<p class="live-card-reason"><span>小幫手推薦原因：</span>' + escapeHtml(r.reason) + '</p>'
                : '';
            var isSelected = state.selectedPlaceId === r.placeId;
            var externalLinksHtml = isSelected ? renderExternalLinks(r.externalLinks) : '';
            var mealRecordLinkHtml = MEAL_RECORDS_URL
                ? '<a href="' + escapeHtml(MEAL_RECORDS_URL + '?restaurant=' + encodeURIComponent(r.name || '')) + '" class="live-external-link">🍽 飲食紀錄</a>'
                : '';
            var actionHtml = isSelected
                ? '<div class="live-selected-actions">' +
                      '<a href="' + escapeHtml(r.navigationUrl) + '" target="_blank" rel="noopener noreferrer" class="live-external-link">開始導航</a>' +
                      mealRecordLinkHtml +
                  '</div>'
                : '<button type="button" class="live-btn live-btn-select" data-place-id="' + escapeHtml(r.placeId) + '">就選這家</button>';
            var favoriteText = r.isFavorite ? '♥' : '♡';
            var favoriteLabel = r.isFavorite ? '取消收藏' : '加入收藏';

            card.innerHTML =
                photoHtml +
                '<div class="live-card-body">' +
                '<div class="live-card-topline">' +
                '<div class="live-card-title-row"><span class="live-card-name">' + escapeHtml(r.name) + '</span>' +
                '<button type="button" class="live-favorite-btn' + (r.isFavorite ? ' live-favorite-btn-active' : '') + '" data-place-id="' + escapeHtml(r.placeId) + '" aria-label="' + favoriteLabel + '" title="' + favoriteLabel + '">' + favoriteText + '</button></div>' +
                '<span class="live-card-distance">' + r.distanceKm.toFixed(1) + ' 公里</span></div>' +
                '<div class="live-card-meta">' + openNowHtml + categoryHtml + '<span class="live-pill">' + priceDisplay + '</span></div>' +
                '<span class="live-card-address">' + escapeHtml(r.address) + '</span>' +
                reasonHtml +
                actionHtml +
                externalLinksHtml +
                '</div>';

            containerEl.appendChild(card);
        });

        containerEl.querySelectorAll('.live-btn-select').forEach(function (btn) {
            btn.addEventListener('click', function () {
                onSelectRestaurant(btn.getAttribute('data-place-id'));
            });
        });
        containerEl.querySelectorAll('.live-favorite-btn').forEach(function (btn) {
            btn.addEventListener('click', function () {
                var placeId = btn.getAttribute('data-place-id');
                var restaurant = restaurants.find(function (r) {
                    return r.placeId === placeId;
                });
                if (restaurant) toggleFavorite(restaurant, btn);
            });
        });
    }

    function renderResultSection(containerEl, result, title, showOpening) {
        containerEl.innerHTML = '';

        if (title) {
            var heading = document.createElement('h2');
            heading.className = 'live-section-title';
            heading.textContent = title;
            containerEl.appendChild(heading);
        }

        if (showOpening) {
            var opening = document.createElement('p');
            opening.className = 'live-opening';
            opening.textContent = result.opening;
            containerEl.appendChild(opening);
        }

        if (result.relaxed) {
            var relaxedNote = document.createElement('p');
            relaxedNote.className = 'live-relaxed-note';
            relaxedNote.textContent = '附近符合原條件的餐廳不夠多，已自動放寬距離與價位範圍。';
            containerEl.appendChild(relaxedNote);
        }

        var list = document.createElement('div');
        list.className = 'live-restaurant-list';
        containerEl.appendChild(list);
        renderRestaurantList(list, result.restaurants);
    }

    function findRestaurant(placeId) {
        var results = [state.round1, state.round2];
        for (var i = 0; i < results.length; i++) {
            if (!results[i] || !results[i].restaurants) continue;
            var match = results[i].restaurants.find(function (r) {
                return r.placeId === placeId;
            });
            if (match) return match;
        }
        return null;
    }

    function logSelection(restaurant) {
        if (!LOG_SELECTION_URL || !restaurant) return;
        // 上報「使用者選了哪間」，屬回饋收集，失敗不影響推薦流程
        fetch(LOG_SELECTION_URL, {
            method: 'POST',
            headers: jsonHeaders(),
            body: JSON.stringify({
                restaurant: restaurant,
                mood: state.queryInput ? state.queryInput.mood : null,
                motivation: state.queryInput ? state.queryInput.motivation : null,
            }),
        })
        .then(function (res) {
            if (res.ok) {
                loadPendingRatings(true);
            }
        })
        .catch(function () {});
    }

    function onSelectRestaurant(placeId) {
        state.selectedPlaceId = placeId;
        logSelection(findRestaurant(placeId));
        renderResults();
    }

    function renderResults() {
        renderResultSection(el('live-round1'), state.round1, null, true);

        var showRescue = state.round1.restaurants.length < 3 && !state.selectedPlaceId;
        var foundNothing = state.round1.restaurants.length === 0;

        el('live-rescue-prompt').hidden = !showRescue;
        el('live-rescue-text').hidden = foundNothing;
        el('live-round2-btn').hidden = showRescue || !!state.round2 || !!state.selectedPlaceId;
        el('live-startover-link').hidden = showRescue;

        var round2El = el('live-round2');
        if (state.round2) {
            round2El.hidden = false;
            renderResultSection(round2El, state.round2, '次輪推薦', false);
            round2El.scrollIntoView({ behavior: 'smooth', block: 'start' });
        } else {
            round2El.hidden = true;
        }
    }

    el('live-widen-btn').addEventListener('click', async function () {
        var btn = this;
        btn.disabled = true;
        btn.textContent = '尋找中...';
        showError(null);
        try {
            var needed = 3 - state.round1.restaurants.length;
            var response = await fetch(RECOMMEND_WIDEN_URL, {
                method: 'POST',
                headers: jsonHeaders(),
                body: JSON.stringify({
                    lat: state.queryInput.lat,
                    lng: state.queryInput.lng,
                    distanceKm: state.queryInput.distanceKm,
                    mood: state.queryInput.mood,
                    motivation: state.queryInput.motivation,
                    priceLevel: state.queryInput.priceLevel,
                    profile: state.profile,
                    tierQueries: state.round1.tierQueries,
                    excludePlaceIds: state.round1.restaurants.map(function (r) { return r.placeId; }),
                    needed: needed,
                }),
            });
            var data = await parseJsonResponse(response);
            state.round1.rescued = false;
            state.round1.restaurants = state.round1.restaurants.concat(data.restaurants);
            renderResults();
        } catch (error) {
            showRecommendError(error);
        } finally {
            btn.disabled = false;
            btn.textContent = '放寬搜尋';
        }
    });

    el('live-round2-btn').addEventListener('click', async function () {
        var btn = this;
        btn.disabled = true;
        btn.textContent = '尋找中...';
        showError(null);
        try {
            var excludeIds = state.round1.restaurants.map(function (r) { return r.placeId; });
            var result = await callRecommend(2, excludeIds, state.round1.tierQueries);
            state.round2 = result;
            renderResults();
        } catch (error) {
            showRecommendError(error);
        } finally {
            btn.disabled = false;
            btn.textContent = '都不喜歡，幫我換一批';
        }
    });

    function startOver() {
        state.round1 = null;
        state.round2 = null;
        state.queryInput = null;
        state.selectedPlaceId = null;
        showError(null);
        showStep('query');
    }
    el('live-startover-btn').addEventListener('click', startOver);
    el('live-startover-link').addEventListener('click', startOver);

    // ---- Pending ratings (feedback loop) ----

    var pendingItems = [];
    var pendingIndex = 0;

    function setPendingExpanded(expanded) {
        var pendingEl = el('live-pending');
        var toggleEl = el('live-pending-toggle');
        var panelEl = el('live-pending-panel');
        pendingEl.classList.toggle('is-open', expanded);
        toggleEl.setAttribute('aria-expanded', String(expanded));
        panelEl.hidden = !expanded;
    }

    function updatePendingCount() {
        var remaining = Math.max(pendingItems.length - pendingIndex, 0);
        el('live-pending-count').textContent = remaining;
        if (remaining === 0) {
            el('live-pending').hidden = true;
        }
    }

    function ratePending(placeId, rating, starsEl, errorEl) {
        starsEl.setAttribute('aria-disabled', 'true');
        starsEl.querySelectorAll('.live-star').forEach(function (star) {
            star.disabled = true;
        });
        errorEl.hidden = true;

        fetch(RATE_MEAL_URL, {
            method: 'POST',
            headers: jsonHeaders(),
            body: JSON.stringify({ placeId: placeId, rating: rating }),
        })
            .then(parseJsonResponse)
            .then(function () {
                var listEl = el('live-pending-list');
                listEl.innerHTML = '<div class="live-pending-success" role="status">' +
                    '<span aria-hidden="true">✓</span>' +
                    '<strong>已記錄 ' + rating + ' 星，謝謝！</strong>' +
                    '</div>';
                window.setTimeout(function () {
                    pendingIndex += 1;
                    updatePendingCount();
                    if (pendingIndex < pendingItems.length) {
                        renderCurrentPending();
                    }
                }, 900);
            })
            .catch(function (error) {
                starsEl.setAttribute('aria-disabled', 'false');
                starsEl.querySelectorAll('.live-star').forEach(function (star) {
                    star.disabled = false;
                });
                errorEl.hidden = false;
                errorEl.textContent = error.message || '評分送出失敗，請稍後再試';
            });
    }

    function renderPendingCard(item, position, total) {
        var card = document.createElement('div');
        card.className = 'live-pending-card';

        var categoryHtml = item.category ? '<span class="live-pill">' + escapeHtml(item.category) + '</span>' : '';

        card.innerHTML =
            '<div class="live-pending-card-head">' +
                '<div class="live-pending-identity">' +
                    '<strong class="live-pending-name">' + escapeHtml(item.name) + '</strong>' +
                    categoryHtml +
                '</div>' +
                '<button type="button" class="live-pending-collapse" aria-label="收合待評分區塊"><span aria-hidden="true"></span></button>' +
            '</div>' +
            '<div class="live-pending-stars" role="group" aria-label="評分 ' + escapeHtml(item.name) + '"></div>' +
            '<p class="live-pending-error" role="alert" hidden></p>' +
            '<div class="live-pending-footer">' +
                '<button type="button" class="live-pending-later">稍後再說</button>' +
                '<span aria-label="待評分進度">' + position + ' / ' + total + '</span>' +
            '</div>';

        var starsEl = card.querySelector('.live-pending-stars');
        var errorEl = card.querySelector('.live-pending-error');
        card.querySelector('.live-pending-collapse').addEventListener('click', function () {
            setPendingExpanded(false);
            el('live-pending-toggle').focus();
        });
        card.querySelector('.live-pending-later').addEventListener('click', function () {
            setPendingExpanded(false);
            el('live-pending-toggle').focus();
        });
        for (var i = 1; i <= 5; i++) {
            (function (value) {
                var star = document.createElement('button');
                star.type = 'button';
                star.className = 'live-star';
                star.textContent = '☆';
                star.setAttribute('aria-label', value + ' 星');
                star.addEventListener('mouseenter', function () {
                    paintStars(starsEl, value);
                });
                star.addEventListener('mouseleave', function () {
                    paintStars(starsEl, Number(starsEl.getAttribute('data-rated') || 0));
                });
                star.addEventListener('click', function () {
                    if (starsEl.getAttribute('aria-disabled') === 'true') return;
                    starsEl.setAttribute('data-rated', value);
                    paintStars(starsEl, value);
                    ratePending(item.placeId, value, starsEl, errorEl);
                });
                starsEl.appendChild(star);
            })(i);
        }
        return card;
    }

    function renderCurrentPending() {
        var listEl = el('live-pending-list');
        listEl.innerHTML = '';
        if (pendingIndex >= pendingItems.length) return;
        listEl.appendChild(renderPendingCard(
            pendingItems[pendingIndex],
            pendingIndex + 1,
            pendingItems.length
        ));
    }

    function paintStars(starsEl, count) {
        var stars = starsEl.querySelectorAll('.live-star');
        stars.forEach(function (star, index) {
            var filled = index < count;
            star.textContent = filled ? '★' : '☆';
            star.classList.toggle('live-star-filled', filled);
        });
    }

    function loadPendingRatings(expand) {
        if (!PENDING_RATINGS_URL) return;
        fetch(PENDING_RATINGS_URL, { headers: { 'X-CSRFToken': CSRF_TOKEN } })
            .then(parseJsonResponse)
            .then(function (data) {
                var items = (data && data.pending) || [];
                if (items.length === 0) {
                    el('live-pending').hidden = true;
                    return;
                }
                pendingItems = items;
                pendingIndex = 0;
                updatePendingCount();
                renderCurrentPending();
                setPendingExpanded(expand === true);
                el('live-pending').hidden = false;
            })
            .catch(function () {});
    }

    el('live-pending-toggle').addEventListener('click', function () {
        setPendingExpanded(true);
        var firstStar = el('live-pending-list').querySelector('.live-star');
        if (firstStar) firstStar.focus();
    });

    loadPendingRatings(false);
})();
