import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def versioned_static(path):
    """回傳帶檔案 mtime 版本號的靜態資源網址，改檔即讓瀏覽器快取失效。

    例：{% versioned_static 'recommendations/live_recommend.js' %}
        -> /static/recommendations/live_recommend.js?v=1720000000
    找不到實體檔案時退回一般 static（不加版本號）。
    """
    url = static(path)
    absolute_path = finders.find(path)
    if absolute_path and os.path.exists(absolute_path):
        version = int(os.path.getmtime(absolute_path))
        sep = '&' if '?' in url else '?'
        return f'{url}{sep}v={version}'
    return url
