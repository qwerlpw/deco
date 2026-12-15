from django.urls import path
from . import views, api

urlpatterns = [
    path("", views.home, name="home"),
    path("curtains/", views.product_list, {"line": "curtain"}, name="curtains"),
    path("curtains/<slug:category_slug>/", views.product_list, {"line": "curtain"}, name="curtain_category"),
    path("rugs/", views.product_list, {"line": "rug"}, name="rugs"),
    path("rugs/<slug:category_slug>/", views.product_list, {"line": "rug"}, name="rug_category"),
    path("products/<slug:slug>/", views.product_detail, name="product_detail"),
    path("looks/", views.looks, name="looks"), path("looks/<slug:slug>/", views.look_detail, name="look_detail"),
    path("cases/", views.cases, name="cases"), path("cases/<slug:slug>/", views.case_detail, name="case_detail"),
    path("news/", views.news, name="news"), path("news/<slug:slug>/", views.article_detail, name="article_detail"),
    path("process/", views.content_page, {"page": "process"}, name="process"),
    path("about/", views.content_page, {"page": "about"}, name="about"),
    path("qualifications/", views.content_page, {"page": "qualifications"}, name="qualifications"),
    path("contact/", views.content_page, {"page": "contact"}, name="contact"),
    path("privacy/", views.content_page, {"page": "privacy"}, name="privacy"),
    path("wishlist/", views.content_page, {"page": "wishlist"}, name="wishlist"),
    path("inquiries/", views.inquiry_submit, name="inquiry_submit"),
    path("inquiries/success/", views.content_page, {"page": "success"}, name="inquiry_success"),
    path("search/", views.search, name="search"), path("robots.txt", views.robots, name="robots"),
    path("api/products/", api.ProductListApi.as_view()), path("api/looks/", api.LookListApi.as_view()),
    path("api/articles/", api.ArticleListApi.as_view()), path("api/inquiries/", api.InquiryApi.as_view()),
]
