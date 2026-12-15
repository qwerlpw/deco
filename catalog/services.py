import hashlib
from ipaddress import ip_address
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .forms import InquiryForm
from .models import Inquiry, SiteConfig

class RateLimitError(Exception):
    pass

def client_ip(request):
    peer = request.META.get("REMOTE_ADDR", "unknown")
    if peer in settings.TRUSTED_PROXY_IPS:
        try:
            return str(ip_address(request.META.get("HTTP_X_REAL_IP", "")))
        except ValueError:
            pass
    return peer

def consume_limit(key, limit, seconds):
    cache.add(key, 0, seconds)
    try:
        count = cache.incr(key)
    except ValueError:
        cache.add(key, 1, seconds)
        count = 1
    return count <= limit

class InquiryNotifier:
    def notify(self, inquiry):
        raise NotImplementedError

class NullNotifier(InquiryNotifier):
    def notify(self, inquiry):
        return None

NOTIFIERS = {"null": NullNotifier}

def notify_inquiry(inquiry):
    for name in SiteConfig.get_solo().notifiers or ["null"]:
        NOTIFIERS.get(name, NullNotifier)().notify(inquiry)

def submit_inquiry(data, request, source="表单"):
    if data.get("company"):
        return None, True
    ip = client_ip(request)
    key = "inquiry:" + hashlib.sha256(ip.encode()).hexdigest()
    if not consume_limit(key, 3, 600):
        raise RateLimitError("提交较频繁，请 10 分钟后再试，或直接电话详谈。")
    form = InquiryForm(data)
    if not form.is_valid():
        raise ValidationError({field: list(errors) for field, errors in form.errors.items()})
    values = {key: value for key, value in form.cleaned_data.items() if key not in {"privacy_consent", "company"}}
    with transaction.atomic():
        inquiry, created = Inquiry.objects.get_or_create(phone=values["phone"], submitted_on=timezone.localdate(), defaults={**values, "source": source})
        if not created:
            # 更新同日线索，合并次数及新意向均保留，不对访客泄露是否已留资。
            inquiry = Inquiry.objects.select_for_update().get(pk=inquiry.pk)
            for key, value in values.items():
                if key == "items" and not value:
                    continue  # 补充联系方式时不清空此前的产品意向。
                setattr(inquiry, key, value)
            inquiry.duplicate_count += 1
            inquiry.status = "new"
            inquiry.source = source
            inquiry.save()
    notify_inquiry(inquiry)
    return inquiry, created
