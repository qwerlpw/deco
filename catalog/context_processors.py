from .models import SiteConfig

def site_context(request):
    return {"site": SiteConfig.get_solo()}
