import hashlib
from django.core.cache import cache
from django.http import HttpResponse
from .services import consume_limit, client_ip

class AdminLoginThrottle:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/admin/login/" and request.method == "POST":
            ip = client_ip(request)
            key = "admin-login:" + hashlib.sha256(ip.encode()).hexdigest()
            if not consume_limit(key, 5, 600):
                return HttpResponse("登录尝试过多，请 10 分钟后再试。", status=429)
            response = self.get_response(request)
            if request.user.is_authenticated:
                cache.delete(key)
            return response
        return self.get_response(request)
