from django.conf import settings

PLACES_PHOTO_NOTE = 'Google Places 帳單未啟用，暫不提供商家照片（非程式錯誤）'


def places_photo_note(request):
    """GOOGLE_PLACES_PHOTOS_ENABLED=False 時，提供「沒有商家照片」的原因備註給模板與前端。"""
    if getattr(settings, 'GOOGLE_PLACES_PHOTOS_ENABLED', True):
        return {'places_photo_note': ''}
    return {'places_photo_note': PLACES_PHOTO_NOTE}
