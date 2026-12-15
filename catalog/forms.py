import json
from django import forms
from django.core.exceptions import ValidationError
from .models import Inquiry, Product, Sku

class InquiryForm(forms.ModelForm):
    privacy_consent = forms.BooleanField(label="我已阅读并同意隐私政策", required=True, error_messages={"required": "请阅读并同意隐私政策。"})
    company = forms.CharField(required=False, widget=forms.HiddenInput)
    items = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Inquiry
        fields = ["category_intent", "contact_name", "phone", "city", "window_size", "room_size", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 3}), "category_intent": forms.RadioSelect}

    def clean_privacy_consent(self):
        if self.data.get("privacy_consent") not in (True, "true", "on", "1"):
            raise ValidationError("请阅读并同意隐私政策。")
        return True

    def clean_items(self):
        raw = self.data.get("items", [])
        if isinstance(raw, str):
            try:
                raw = json.loads(raw or "[]")
            except (ValueError, TypeError):
                raise ValidationError("意向清单格式有误，请重新加入产品。")
        if not isinstance(raw, list) or len(raw) > 30:
            raise ValidationError("意向清单最多包含 30 个规格。")
        snapshots = []
        for item in raw:
            if not isinstance(item, dict) or type(item.get("quantity")) is not int or not 1 <= item["quantity"] <= 99:
                raise ValidationError("产品数量须为 1–99 的整数。")
            if type(item.get("product_id")) is not int:
                raise ValidationError("产品信息有误，请重新加入清单。")
            product = Product.objects.filter(pk=item["product_id"], published=True).first()
            if not product:
                raise ValidationError("清单中有已下架产品，请移除后重试。")
            sku = None
            if item.get("sku_id") is not None:
                if type(item["sku_id"]) is not int:
                    raise ValidationError("产品规格有误，请重新选择。")
                sku = Sku.objects.filter(pk=item["sku_id"], product=product).first()
                if not sku:
                    raise ValidationError("产品规格已变更，请重新选择。")
            snapshots.append({
                "product_id": product.pk, "sku_id": sku.pk if sku else None,
                "name": product.name, "slug": product.slug, "line": product.line,
                "spec_name": sku.spec_name if sku else "", "size_label": sku.size_label if sku else "",
                "quantity": item["quantity"], "est_price": str(product.est_price), "price_mode": product.price_mode,
            })
        return snapshots

    def clean_message(self):
        message = self.cleaned_data.get("message", "")
        if len(message) > 2000:
            raise ValidationError("备注请控制在 2000 字以内。")
        return message
