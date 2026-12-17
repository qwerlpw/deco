"""媒体文件回收：后台删除内容或替换图片后，清理 storage 中残留的主图与派生尺寸。

只覆盖走 default_storage 的 ImageField；`demo_image` 这类静态路径字段不受影响。
信号在 apps.ready() 里按 sender 显式注册，不使用全局 @receiver，避免误挂到其它模型。
"""

from functools import partial

from django.db import transaction
from django.db.models import Q
from django.db.models.signals import post_delete, post_save, pre_save

from .images import delete_storage_files


def _image_field_map():
    """模型 -> 需要回收 storage 文件的字段名。延迟 import 规避应用加载期循环导入。"""
    from .models import (
        Article, CaseProject, Category, HeroSlide, Look,
        ProductImage, Qualification, SiteConfig,
    )
    return {
        Category: ("image",),
        ProductImage: ("image",),
        Look: ("cover",),
        CaseProject: ("cover",),
        Article: ("cover",),
        HeroSlide: ("image",),
        Qualification: ("image",),
        SiteConfig: ("wechat_qr", "company_image"),
    }


def _delete_if_unused(source, using):
    if not source or not source.name:
        return
    for model, fields in _image_field_map().items():
        references = Q()
        for name in fields:
            references |= Q(**{name: source.name})
        if model._default_manager.using(using).filter(references).exists():
            return
    delete_storage_files(source)


def _purge_on_delete(sender, instance, using, **kwargs):
    for name in _image_field_map().get(sender, ()):
        source = getattr(instance, name, None)
        # 文件删除不能回滚，必须等数据库提交且没有其他引用后再清理。
        transaction.on_commit(partial(_delete_if_unused, source, using), using=using)


def _remember_replaced_files(sender, instance, using, update_fields=None, raw=False, **kwargs):
    instance._replaced_media = []
    fields = _image_field_map().get(sender, ())
    if update_fields is not None:
        fields = tuple(name for name in fields if name in update_fields)
    if raw or not fields or instance.pk is None:
        return
    old = sender._default_manager.using(using).filter(pk=instance.pk).first()
    if not old:
        return
    for name in fields:
        previous = getattr(old, name)
        current = str(getattr(instance, name, "") or "")
        if previous and previous.name != current:
            instance._replaced_media.append(previous)


def _purge_on_replace(sender, instance, using, **kwargs):
    for source in instance.__dict__.pop("_replaced_media", ()):
        transaction.on_commit(partial(_delete_if_unused, source, using), using=using)


def connect_media_cleanup():
    """apps.ready() 调用。dispatch_uid 保证重复调用只挂一次。"""
    for sender in _image_field_map():
        post_delete.connect(
            _purge_on_delete, sender=sender, dispatch_uid=f"deco_purge_{sender.__name__}")
        pre_save.connect(
            _remember_replaced_files, sender=sender, dispatch_uid=f"deco_remember_{sender.__name__}")
        post_save.connect(
            _purge_on_replace, sender=sender, dispatch_uid=f"deco_replace_{sender.__name__}")
