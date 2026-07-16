(function () {
    'use strict';

    var dataElement = document.getElementById('weekly-mood-data');
    var canvas = document.getElementById('weeklyMoodChart');
    if (!dataElement || !canvas || typeof Chart === 'undefined') return;

    var colors = {
        stressed: '#5D7183', sad: '#8FA9BC', happy: '#DDA75E',
        tired: '#9CAD75', angry: '#C96A5A', bored: '#D8D1C5'
    };
    var activeItems = JSON.parse(dataElement.textContent).filter(function (item) {
        return item.count > 0;
    });
    var totalDays = activeItems.reduce(function (sum, item) { return sum + item.count; }, 0);
    var centerText = {
        id: 'centerText',
        afterDraw: function (chart) {
            var point = chart.getDatasetMeta(0).data[0];
            if (!point) return;
            var context = chart.ctx;
            context.save();
            context.textAlign = 'center';
            context.fillStyle = '#5D432B';
            context.font = '700 26px sans-serif';
            context.fillText(totalDays + ' 天', point.x, point.y - 2);
            context.fillStyle = '#766d60';
            context.font = '13px sans-serif';
            context.fillText('本週紀錄', point.x, point.y + 22);
            context.restore();
        }
    };

    new Chart(canvas, {
        type: 'doughnut',
        data: {
            labels: activeItems.map(function (item) { return item.label; }),
            datasets: [{
                data: activeItems.map(function (item) { return item.count; }),
                backgroundColor: activeItems.map(function (item) { return colors[item.mood]; }),
                borderColor: '#FFFDF8', borderWidth: 5, hoverOffset: 10
            }]
        },
        plugins: [centerText],
        options: {
            responsive: true, maintainAspectRatio: false, cutout: '58%',
            plugins: {
                legend: { display: false },
                tooltip: { callbacks: { label: function (context) {
                    var days = context.raw;
                    var percentage = totalDays ? Math.round(days / totalDays * 100) : 0;
                    return context.label + '：' + days + ' 天（' + percentage + '%）';
                } } }
            }
        }
    });
}());
