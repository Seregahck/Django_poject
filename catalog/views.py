from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from django.utils.decorators import method_decorator
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.core.cache import cache

from .forms import ProductForm
from .models import Product, Category
from .services import ProductService
import logging

logger = logging.getLogger(__name__)


# ============= СУЩЕСТВУЮЩИЕ MIXIN =============

class ProductMixin:
    model = Product
    form_class = ProductForm
    success_url = reverse_lazy('catalog:product_list')


class OwnerOrModeratorMixin(UserPassesTestMixin):
    """Изменять/удалять может владелец или пользователь с правом can_unpublish_product."""

    def test_func(self):
        product = self.get_object()
        user = self.request.user
        return (
                product.owner == user
                or user.has_perm('catalog.can_unpublish_product')
        )


# ============= ЗАДАНИЕ 2: Кеширование страницы продукта =============

@method_decorator(cache_page(60 * 15), name='dispatch')  # Кешируем на 15 минут
@method_decorator(vary_on_headers('Accept-Encoding'), name='dispatch')
class ProductDetailView(DetailView):
    """
    Детальная страница продукта с кешированием
    Задание 2: Настройка кеширования для страницы продукта
    """
    model = Product
    template_name = 'catalog/product_detail.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Получаем данные через сервис для низкоуровневого кеширования
        if self.object.slug:
            product_data = ProductService.get_product_detail(self.object.slug)

            if product_data:
                # Проверяем, есть ли в кеше
                cache_key = f'product_{self.object.slug}'
                is_cached = cache.get(cache_key) is not None

                context['product_data'] = product_data
                context['is_cached'] = is_cached
                context['cache_key'] = cache_key

                # Добавляем похожие продукты
                if 'similar_products' in product_data:
                    context['similar_products'] = product_data['similar_products']

        return context


# ============= ЗАДАНИЕ 3: Список продуктов в категории =============

def category_products(request, category_id=None, slug=None):
    """
    Представление для отображения списка продуктов в категории
    Задание 3: Принимает ID/slug, использует сервис, шаблон корректно отображает данные
    """
    # Получаем данные через сервис
    if category_id:
        data = ProductService.get_products_by_category(category_id)
    elif slug:
        data = ProductService.get_products_by_category_slug(slug)
    else:
        data = None

    if not data:
        context = {
            'error': 'Категория не найдена',
            'products': [],
            'category': None,
        }
        return render(request, 'catalog/category_products.html', context)

    # Получаем информацию о кеше
    cache_info = ProductService.get_cache_info(data['category_id'])

    context = {
        'category': {
            'id': data['category_id'],
            'name': data['category_name'],
            'slug': data['category_slug'],
            'description': data['category_description'],
            'image': data['category_image'],
        },
        'products': data['products'],
        'product_count': data['product_count'],
        'cache_info': cache_info,
        'cached_at': data.get('cached_at'),
        'is_cached': cache_info['is_cached'],
        'cache_timeout': ProductService.CACHE_TIMEOUT,
        'cache_key': ProductService.CATEGORY_CACHE_KEY.format(id=data['category_id']),
    }

    return render(request, 'catalog/category_products.html', context)


# ============= ЗАДАНИЕ 4: Низкоуровневое кеширование =============

def category_products_cached(request, category_id):
    """
    Демонстрационная версия с явным низкоуровневым кешированием
    Задание 4: Добавьте низкоуровневое кеширование для списка продуктов
    """
    cache_key = f'category_view_{category_id}'
    cached_response = cache.get(cache_key)

    if cached_response:
        logger.info(f"[CACHE HIT] Представление категории {category_id} из кеша")
        return cached_response

    logger.info(f"[CACHE MISS] Генерация представления категории {category_id}")

    # Генерируем ответ
    data = ProductService.get_products_by_category(category_id)

    if not data:
        context = {
            'error': 'Категория не найдена',
            'products': [],
            'category': None,
        }
        response = render(request, 'catalog/category_products.html', context, status=404)
    else:
        cache_info = ProductService.get_cache_info(data['category_id'])
        context = {
            'category': {
                'id': data['category_id'],
                'name': data['category_name'],
                'slug': data['category_slug'],
                'description': data['category_description'],
                'image': data['category_image'],
            },
            'products': data['products'],
            'product_count': data['product_count'],
            'cache_info': cache_info,
            'cached_at': data.get('cached_at'),
            'is_cached': False,  # Это представление не использует кеш сервиса
            'low_level_cache': True,
            'cache_timeout': ProductService.CACHE_TIMEOUT,
            'cache_key': cache_key,
        }
        response = render(request, 'catalog/category_products.html', context)

    # Сохраняем в кеш на 5 минут
    cache.set(cache_key, response, 300)
    logger.info(f"[CACHE SET] Представление категории {category_id} сохранено в кеш")

    return response


# ============= СУЩЕСТВУЮЩИЕ ПРЕДСТАВЛЕНИЯ =============

class ProductListView(ListView):
    model = Product
    template_name = 'catalog/product_list.html'
    context_object_name = 'products'
    ordering = ['-created_at']
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        return queryset


class ProductCreateView(LoginRequiredMixin, ProductMixin, CreateView):
    template_name = 'catalog/product_form.html'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, 'Продукт успешно создан!')
        # Очищаем кеш категории при создании нового продукта
        if form.instance.category:
            ProductService.clear_category_cache(form.instance.category.id)
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Пожалуйста, исправьте ошибки в форме.')
        return super().form_invalid(form)


class ProductUpdateView(LoginRequiredMixin, OwnerOrModeratorMixin, ProductMixin, UpdateView):
    template_name = 'catalog/product_form.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Продукт успешно обновлен!')
        # Очищаем кеш при обновлении
        if form.instance.category:
            ProductService.clear_category_cache(form.instance.category.id)
            if form.instance.slug:
                ProductService.clear_product_cache(form.instance.slug)
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Пожалуйста, исправьте ошибки в форме.')
        return super().form_invalid(form)


class ProductDeleteView(LoginRequiredMixin, OwnerOrModeratorMixin, DeleteView):
    model = Product
    template_name = 'catalog/product_confirm_delete.html'
    success_url = reverse_lazy('catalog:product_list')

    def delete(self, request, *args, **kwargs):
        product = self.get_object()
        product_name = product.name
        category_id = product.category_id if product.category else None

        # Очищаем кеш перед удалением
        if category_id:
            ProductService.clear_category_cache(category_id)
            if product.slug:
                ProductService.clear_product_cache(product.slug)

        response = super().delete(request, *args, **kwargs)
        messages.success(request, f'Продукт "{product_name}" успешно удален!')
        return response


# ============= АДМИНИСТРАТИВНЫЕ ФУНКЦИИ ДЛЯ КЕША =============

@staff_member_required
def cache_status(request):
    """Просмотр статуса кеша (только для администраторов)"""
    try:
        from django_redis import get_redis_connection
        redis_conn = get_redis_connection('default')
        redis_info = redis_conn.info()
        redis_stats = {
            'connected_clients': redis_info.get('connected_clients', 0),
            'used_memory': redis_info.get('used_memory_human', '0'),
            'total_commands_processed': redis_info.get('total_commands_processed', 0),
            'uptime': redis_info.get('uptime_in_seconds', 0),
            'redis_version': redis_info.get('redis_version', 'unknown'),
        }
    except Exception as e:
        redis_stats = {'error': str(e)}

    # Получаем все категории
    categories = Category.objects.filter(is_active=True)
    cache_statuses = []

    for category in categories:
        info = ProductService.get_cache_info(category.id)
        cache_statuses.append({
            'category_id': category.id,
            'category_name': category.name,
            'is_cached': info['is_cached'],
            'ttl_remaining': info['ttl_remaining'],
            'product_count': info['product_count'],
            'cached_at': info['cached_at'],
            'cache_key': info['cache_key'],
        })

    context = {
        'cache_statuses': cache_statuses,
        'total_cached': sum(1 for s in cache_statuses if s['is_cached']),
        'total_categories': len(cache_statuses),
        'redis_stats': redis_stats,
        'cache_timeout': ProductService.CACHE_TIMEOUT,
    }

    return render(request, 'catalog/cache_status.html', context)


@staff_member_required
def clear_category_cache(request, category_id):
    """Очистка кеша категории"""
    success = ProductService.clear_category_cache(category_id)
    return JsonResponse({
        'success': success,
        'message': f'Кеш категории {category_id} очищен' if success else 'Ошибка очистки'
    })


@staff_member_required
def clear_all_cache(request):
    """Очистка всего кеша"""
    success = ProductService.clear_all_cache()
    return JsonResponse({
        'success': success,
        'message': 'Весь кеш очищен' if success else 'Ошибка очистки'
    })
