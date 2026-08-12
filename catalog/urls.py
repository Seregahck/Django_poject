from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    # Существующие URL для CRUD
    path('', views.ProductListView.as_view(), name='product_list'),
    path('product/<int:pk>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('product/create/', views.ProductCreateView.as_view(), name='product_create'),
    path('product/<int:pk>/update/', views.ProductUpdateView.as_view(), name='product_update'),
    path('product/<int:pk>/delete/', views.ProductDeleteView.as_view(), name='product_delete'),

    # Задание 2: Детальная страница продукта с кешированием (по slug)
    path('product/slug/<slug:slug>/', views.ProductDetailView.as_view(), name='product_detail_slug'),

    # Задание 3: Список продуктов в категории
    path('category/<int:category_id>/', views.category_products, name='category_products'),
    path('category/slug/<slug:slug>/', views.category_products, name='category_products_slug'),

    # Задание 4: Низкоуровневое кеширование
    path('category-cached/<int:category_id>/', views.category_products_cached, name='category_products_cached'),

    # Административные URL для управления кешем
    path('admin/cache/status/', views.cache_status, name='cache_status'),
    path('admin/cache/clear/<int:category_id>/', views.clear_category_cache, name='clear_category_cache'),
    path('admin/cache/clear-all/', views.clear_all_cache, name='clear_all_cache'),
]