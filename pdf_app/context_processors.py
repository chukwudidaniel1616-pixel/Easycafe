from .models import SiteConfig

def site_config(request):
    try:
        cfg = SiteConfig.get_solo()
    except Exception:
        cfg = None
    return {
        'SITE_CFG': cfg
    } 