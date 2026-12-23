from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Product


class Command(BaseCommand):
    help = "本地一键准备数据库与演示内容；首次运行时交互创建管理员，再绑定到本机启动。"

    def add_arguments(self, parser):
        parser.add_argument("--addrport", default="127.0.0.1:8000", help="runserver 监听地址，默认只绑定本机")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("start_local 仅用于 DEBUG=1 的本地开发环境。")
        if "10.0.2.2" not in settings.ALLOWED_HOSTS:
            settings.ALLOWED_HOSTS = [*settings.ALLOWED_HOSTS, "10.0.2.2"]
        call_command("migrate", verbosity=1)
        if not Product.objects.exists():
            call_command("seed", verbosity=1)
        if not get_user_model().objects.filter(is_superuser=True).exists():
            self.stdout.write("首次启动需要创建后台超级管理员；密码由 Django 校验，不会写入种子账号。")
            call_command("createsuperuser", interactive=True)
        call_command("runserver", options["addrport"])
