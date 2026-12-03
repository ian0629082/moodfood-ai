// 飲食紀錄頁互動：新增紀錄（多張照片）、每週統計、編輯欄位、更換單張照片、刪除整筆紀錄。
(function () {
    var script = document.currentScript;
    var MAX_PHOTOS = Number(script.getAttribute('data-max-photos') || 3);
    var CSRF_TOKEN = document.querySelector('#mr-csrf-form [name=csrfmiddlewaretoken]').value;

    // 示範部署（Render 免費方案）不保存上傳照片：平台重啟後檔案會消失，改顯示說明而非破圖。
    function replaceMissingPhoto(img) {
        if (!img || img.dataset.missingHandled) return;
        img.dataset.missingHandled = '1';
        var placeholder = document.createElement('div');
        placeholder.className = 'mr-photo mr-photo-missing';
        placeholder.textContent = '示範環境不保存照片，伺服器重啟後已清除';
        img.replaceWith(placeholder);
    }
    document.addEventListener('error', function (event) {
        var target = event.target;
        if (target && target.tagName === 'IMG' && target.classList.contains('mr-photo')) {
            replaceMissingPhoto(target);
        }
    }, true);
    document.querySelectorAll('img.mr-photo').forEach(function (img) {
        if (img.complete && img.naturalWidth === 0 && img.getAttribute('src')) {
            replaceMissingPhoto(img);
        }
    });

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

    function parseJsonResponse(response) {
        return response.json().then(function (data) {
            if (!response.ok) throw new Error((data && data.error) || '操作失敗，請稍後再試');
            return data;
        });
    }

    function setStatus(el, message, kind) {
        el.hidden = false;
        el.className = el.className.replace(/\blive-meal-photo-(loading|done|failed)\b/g, '').trim();
        if (kind) el.className += ' live-meal-photo-' + kind;
        el.textContent = message;
    }

    // ---- 每週統計 ----
    var statsPanel = document.getElementById('mr-stats');
    var statsUrl = statsPanel.getAttribute('data-stats-url');
    var weekOffset = 0;

    function formatWeekLabel(data) {
        if (data.offset === 0) return '本週';
        var start = data.weekStart.slice(5).replace('-', '/');
        var end = data.weekEnd.slice(5).replace('-', '/');
        return start + ' – ' + end;
    }

    function loadStats() {
        fetch(statsUrl + '?offset=' + weekOffset, { headers: { 'X-CSRFToken': CSRF_TOKEN } })
            .then(parseJsonResponse)
            .then(function (data) {
                statsPanel.querySelector('.mr-week-label').textContent = formatWeekLabel(data);
                document.getElementById('mr-stat-amount').textContent = '＄' + data.totalAmount.toLocaleString();
                document.getElementById('mr-stat-calories').textContent = data.totalCalories.toLocaleString() + ' kcal';
                document.getElementById('mr-stat-count').textContent = data.recordCount + ' 筆';
                statsPanel.querySelector('.mr-week-next').disabled = data.offset >= 0;
            })
            .catch(function () {
                statsPanel.querySelector('.mr-week-label').textContent = '統計載入失敗';
            });
    }

    statsPanel.querySelector('.mr-week-prev').addEventListener('click', function () {
        weekOffset -= 1;
        loadStats();
    });
    statsPanel.querySelector('.mr-week-next').addEventListener('click', function () {
        if (weekOffset < 0) {
            weekOffset += 1;
            loadStats();
        }
    });
    loadStats();

    // ---- 新增紀錄 ----
    var addForm = document.getElementById('mr-add-form');
    var createUrl = addForm.getAttribute('data-create-url');
    var fileInput = document.getElementById('mr-add-files');
    var previews = document.getElementById('mr-previews');
    var photoHint = document.getElementById('mr-photo-hint');
    var addStatus = document.getElementById('mr-add-status');
    var submitBtn = document.getElementById('mr-add-submit');
    var selectedFiles = [];

    document.getElementById('mr-add-photo-btn').addEventListener('click', function () {
        fileInput.click();
    });

    fileInput.addEventListener('change', function () {
        var files = Array.prototype.slice.call(fileInput.files || []);
        files.forEach(function (file) {
            if (selectedFiles.length >= MAX_PHOTOS) return;
            selectedFiles.push(file);
        });
        if (selectedFiles.length >= MAX_PHOTOS && files.length > 0) {
            setStatus(addStatus, '最多只能選 ' + MAX_PHOTOS + ' 張照片，超過的部分不列入。', 'failed');
        } else {
            addStatus.hidden = true;
        }
        fileInput.value = '';
        renderPreviews();
    });

    function renderPreviews() {
        previews.querySelectorAll('img').forEach(function (img) {
            URL.revokeObjectURL(img.src);
        });
        previews.innerHTML = '';
        selectedFiles.forEach(function (file, index) {
            var item = document.createElement('div');
            item.className = 'mr-preview';
            var img = document.createElement('img');
            img.src = URL.createObjectURL(file);
            img.alt = '';
            var remove = document.createElement('button');
            remove.type = 'button';
            remove.className = 'mr-preview-remove';
            remove.setAttribute('aria-label', '移除這張照片');
            remove.textContent = '✕';
            remove.addEventListener('click', function () {
                selectedFiles.splice(index, 1);
                renderPreviews();
            });
            item.appendChild(img);
            item.appendChild(remove);
            previews.appendChild(item);
        });
        photoHint.textContent = selectedFiles.length
            ? '已選 ' + selectedFiles.length + ' / ' + MAX_PHOTOS + ' 張照片'
            : '尚未選擇照片（最多 ' + MAX_PHOTOS + ' 張）';
    }

    addForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var restaurant = document.getElementById('mr-add-restaurant').value.trim();
        if (!restaurant) {
            setStatus(addStatus, '請填寫餐廳名稱。', 'failed');
            return;
        }
        if (selectedFiles.length === 0) {
            setStatus(addStatus, '請至少選擇一張餐點照片。', 'failed');
            return;
        }

        var formData = new FormData();
        selectedFiles.forEach(function (file) {
            formData.append('images', file);
        });
        formData.append('restaurant', restaurant);
        formData.append('food', document.getElementById('mr-add-food').value.trim());
        formData.append('amount', document.getElementById('mr-add-amount').value.trim());
        formData.append('date', document.getElementById('mr-add-date').value);

        submitBtn.disabled = true;
        submitBtn.textContent = '分析中…';
        setStatus(addStatus, '正在辨識餐點並估算熱量（' + selectedFiles.length + ' 張照片），請稍候…', 'loading');

        fetch(createUrl, {
            method: 'POST',
            headers: { 'X-CSRFToken': CSRF_TOKEN },
            body: formData,
        })
            .then(parseJsonResponse)
            .then(function () {
                setStatus(addStatus, '已建立紀錄，正在重新整理…', 'done');
                window.location.href = window.location.pathname;
            })
            .catch(function (error) {
                submitBtn.disabled = false;
                submitBtn.textContent = '建立紀錄';
                setStatus(addStatus, error.message || '建立失敗，請稍後再試', 'failed');
            });
    });

    // ---- 紀錄卡片：編輯／刪除／更換照片 ----
    document.querySelectorAll('.mr-card').forEach(function (card) {
        var statusEl = card.querySelector('.mr-status');
        var editForm = card.querySelector('.mr-edit-form');
        var actions = card.querySelector('.mr-actions');

        card.querySelector('.mr-edit').addEventListener('click', function () {
            editForm.hidden = false;
            actions.hidden = true;
        });
        card.querySelector('.mr-edit-cancel').addEventListener('click', function () {
            editForm.hidden = true;
            actions.hidden = false;
        });

        editForm.addEventListener('submit', function (event) {
            event.preventDefault();
            var saveBtn = editForm.querySelector('.mr-edit-save');
            saveBtn.disabled = true;
            fetch(card.getAttribute('data-update-url'), {
                method: 'POST',
                headers: { 'X-CSRFToken': CSRF_TOKEN, 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    restaurant: editForm.querySelector('.mr-edit-restaurant').value.trim(),
                    food: editForm.querySelector('.mr-edit-food').value.trim(),
                    amount: editForm.querySelector('.mr-edit-amount').value.trim(),
                    date: editForm.querySelector('.mr-edit-date').value,
                }),
            })
                .then(parseJsonResponse)
                .then(function (data) {
                    saveBtn.disabled = false;
                    editForm.hidden = true;
                    actions.hidden = false;
                    card.querySelector('.mr-restaurant').textContent = data.restaurantName;
                    var foodEl = card.querySelector('.mr-food');
                    foodEl.textContent = data.foodName;
                    foodEl.hidden = !data.foodName;
                    var amountEl = card.querySelector('.mr-amount');
                    if (data.amount === null) {
                        amountEl.hidden = true;
                    } else {
                        amountEl.hidden = false;
                        card.querySelector('.mr-amount-value').textContent = data.amount;
                    }
                    card.querySelector('.mr-date').textContent = data.mealDate;
                    statusEl.hidden = true;
                    loadStats();
                })
                .catch(function (error) {
                    saveBtn.disabled = false;
                    setStatus(statusEl, error.message || '儲存失敗，請稍後再試', 'failed');
                });
        });

        card.querySelector('.mr-delete').addEventListener('click', function () {
            showSweetAlert({
                icon: 'warning',
                title: '確定要刪除這筆飲食紀錄嗎？',
                text: '刪除後這筆紀錄的照片與估計熱量將無法復原。',
                showCancelButton: true,
                confirmButtonText: '刪除',
                cancelButtonText: '先保留',
                focusCancel: true,
                reverseButtons: true,
            }).then(function (result) {
                if (!result.isConfirmed) return;
                var delBtn = card.querySelector('.mr-delete');
                delBtn.disabled = true;
                fetch(card.getAttribute('data-delete-url'), {
                    method: 'POST',
                    headers: { 'X-CSRFToken': CSRF_TOKEN },
                })
                    .then(parseJsonResponse)
                    .then(function () {
                        card.remove();
                        loadStats();
                        if (!document.querySelector('.mr-card')) {
                            window.location.href = window.location.pathname;
                        }
                    })
                    .catch(function (error) {
                        delBtn.disabled = false;
                        setStatus(statusEl, error.message || '刪除失敗，請稍後再試', 'failed');
                    });
            });
        });

        card.querySelectorAll('.mr-photo-item').forEach(function (item) {
            var retakeInput = item.querySelector('.mr-retake-file');
            var retakeBtn = item.querySelector('.mr-retake-btn');
            retakeBtn.addEventListener('click', function () {
                retakeInput.click();
            });
            retakeInput.addEventListener('change', function () {
                var file = retakeInput.files && retakeInput.files[0];
                retakeInput.value = '';
                if (!file) return;

                retakeBtn.disabled = true;
                setStatus(statusEl, '正在辨識餐點並重新估算熱量，請稍候…', 'loading');
                var formData = new FormData();
                formData.append('image', file);

                fetch(item.getAttribute('data-retake-url'), {
                    method: 'POST',
                    headers: { 'X-CSRFToken': CSRF_TOKEN },
                    body: formData,
                })
                    .then(parseJsonResponse)
                    .then(function (data) {
                        retakeBtn.disabled = false;
                        var photoEl = item.querySelector('.mr-photo');
                        if (photoEl.tagName !== 'IMG') {
                            // 原本是「照片已清除」的替代區塊，換回 <img> 顯示新照片
                            var newImg = document.createElement('img');
                            newImg.className = 'mr-photo';
                            newImg.alt = '';
                            photoEl.replaceWith(newImg);
                            photoEl = newImg;
                        }
                        photoEl.src = data.imageUrl + '?t=' + Date.now();
                        var caption = item.querySelector('.mr-photo-caption');
                        if (data.status === 'done' && data.calories) {
                            caption.textContent = (data.dish ? data.dish + '・' : '') + '約 ' + data.calories + ' kcal';
                            statusEl.hidden = true;
                        } else {
                            caption.textContent = '無法估算熱量';
                            setStatus(statusEl, '這張照片無法估算熱量，換一張更清楚的餐點照片再試試。', 'failed');
                        }
                        var totalEl = card.querySelector('.mr-total');
                        if (data.recordTotalCalories) {
                            totalEl.hidden = false;
                            card.querySelector('.mr-total-value').textContent = data.recordTotalCalories;
                        } else {
                            totalEl.hidden = true;
                        }
                        loadStats();
                    })
                    .catch(function (error) {
                        retakeBtn.disabled = false;
                        setStatus(statusEl, error.message || '更換照片失敗，請稍後再試', 'failed');
                    });
            });
        });
    });
})();
