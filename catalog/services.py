import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from django.core.cache import cache
from django.db.models import QuerySet
from .models import Category, Product

logger = logging.getLogger(__name__)


class ProductService:
    """
    Сервис для работы с продуктами с низкоуровневым кешированием
    """

    CACHE_TIMEOUT = 300  # 5 минут
    CATEGORY_CACHE_KEY = 'category_{id}'
    PRODUCT_CACHE_KEY = 'product_{slug}'

    @staticmethod
    def get_products_by_category(category_id: int) -> Optional[Dict[str, Any]]:
        """
        Задание 3: Сервисная функция для получения списка продуктов в категории
        Задание 4: Низкоуровневое кеширование списка продуктов

        Ключ: category_{id}
        TTL: 300 секунд
        """
        cache_key = ProductService.CATEGORY_CACHE_KEY.format(id=category_id)

        # Пытаемся получить данные из кеша Redis
        cached_data = cache.get(cache_key)
        if cached_data is not None:
            logger.info(f"[CACHE HIT] Данные категории {category_id} получены из Redis")
            return cached_data

        # Если данных в кеше нет - загружаем из БД
        logger.info(f"[CACHE MISS] Загрузка данных категории {category_id} из БД")

        try:
            # Получаем категорию
            category = Category.objects.get(id=category_id, is_active=True)

            # Получаем все активные опубликованные продукты в этой категории
            products = Product.objects.filter(
                category=category,
                is_active=True,
                is_published=True,
                is_available=True
            ).select_related('category', 'owner').order_by('name')

            # Формируем данные для кеша
            data = {
                'category_id': category.id,
                'category_name': category.name,
                'category_slug': category.slug,
                'category_description': category.description,
                'category_image': category.image.url if category.image else None,
                'products': [
                    {
                        'id': p.id,
                        'name': p.name,
                        'slug': p.slug,
                        'price': str(p.price),
                        'description': p.description,
                        'image_url': p.image.url if p.image else None,
                        'stock': p.stock,
                        'is_available': p.is_available,
                        'is_published': p.is_published,
                        'owner_id': p.owner_id,
                        'owner_name': p.owner.username if p.owner else None,
                        'created_at': p.created_at.isoformat(),
                    }
                    for p in products
                ],
                'product_count': products.count(),
                'cached_at': datetime.now().isoformat(),
            }

            # Сохраняем в Redis с TTL 300 секунд
            cache.set(cache_key, data, ProductService.CACHE_TIMEOUT)
            logger.info(
                f"[CACHE SET] Данные категории {category_id} сохранены в Redis на {ProductService.CACHE_TIMEOUT} сек.")

            return data

        except Category.DoesNotExist:
            logger.error(f"[ERROR] Категория {category_id} не найдена")
            return None
        except Exception as e:
            logger.error(f"[ERROR] Ошибка при получении категории {category_id}: {str(e)}")
            return None

    @staticmethod
    def get_products_by_category_slug(slug: str) -> Optional[Dict[str, Any]]:
        """
        Получение продуктов по slug категории
        """
        try:
            category = Category.objects.get(slug=slug, is_active=True)
            return ProductService.get_products_by_category(category.id)
        except Category.DoesNotExist:
            logger.error(f"[ERROR] Категория с slug '{slug}' не найдена")
            return None

    @staticmethod
    def get_product_detail(slug: str) -> Optional[Dict[str, Any]]:
        """
        Задание 2: Получение детальной информации о продукте с кешированием
        Ключ: product_{slug}
        TTL: 300 секунд
        """
        cache_key = ProductService.PRODUCT_CACHE_KEY.format(slug=slug)

        # Пытаемся получить из кеша
        cached_data = cache.get(cache_key)
        if cached_data is not None:
            logger.info(f"[CACHE HIT] Продукт {slug} получен из Redis")
            return cached_data

        # Загружаем из БД
        logger.info(f"[CACHE MISS] Загрузка продукта {slug} из БД")

        try:
            product = Product.objects.get(slug=slug, is_active=True, is_published=True)

            # Получаем похожие продукты из той же категории
            similar_products = Product.objects.filter(
                category=product.category,
                is_active=True,
                is_published=True,
                is_available=True
            ).exclude(id=product.id)[:4] if product.category else []

            data = {
                'id': product.id,
                'name': product.name,
                'slug': product.slug,
                'price': str(product.price),
                'description': product.description,
                'image_url': product.image.url if product.image else None,
                'stock': product.stock,
                'is_available': product.is_available,
                'is_published': product.is_published,
                'owner': {
                    'id': product.owner_id,
                    'username': product.owner.username if product.owner else None,
                } if product.owner else None,
                'category': {
                    'id': product.category.id,
                    'name': product.category.name,
                    'slug': product.category.slug,
                } if product.category else None,
                'similar_products': [
                    {
                        'id': p.id,
                        'name': p.name,
                        'slug': p.slug,
                        'price': str(p.price),
                        'image_url': p.image.url if p.image else None,
                    }
                    for p in similar_products
                ],
                'created_at': product.created_at.isoformat(),
                'updated_at': product.updated_at.isoformat(),
                'cached_at': datetime.now().isoformat(),
            }

            # Сохраняем в кеш
            cache.set(cache_key, data, ProductService.CACHE_TIMEOUT)
            logger.info(f"[CACHE SET] Продукт {slug} сохранен в Redis на {ProductService.CACHE_TIMEOUT} сек.")

            return data

        except Product.DoesNotExist:
            logger.error(f"[ERROR] Продукт с slug '{slug}' не найден")
            return None
        except Exception as e:
            logger.error(f"[ERROR] Ошибка при получении продукта {slug}: {str(e)}")
            return None

    @staticmethod
    def clear_category_cache(category_id: int) -> bool:
        """Очистка кеша категории"""
        cache_key = ProductService.CATEGORY_CACHE_KEY.format(id=category_id)
        cache.delete(cache_key)
        logger.info(f"[CACHE CLEAR] Кеш категории {category_id} очищен")
        return True

    @staticmethod
    def clear_product_cache(slug: str) -> bool:
        """Очистка кеша продукта"""
        cache_key = ProductService.PRODUCT_CACHE_KEY.format(slug=slug)
        cache.delete(cache_key)
        logger.info(f"[CACHE CLEAR] Кеш продукта {slug} очищен")
        return True

    @staticmethod
    def clear_all_cache() -> bool:
        """Очистка всего кеша"""
        cache.clear()
        logger.info("[CACHE CLEAR] Весь кеш очищен")
        return True

    @staticmethod
    def get_cache_info(category_id: int) -> Dict[str, Any]:
        """Получение информации о кеше категории"""
        cache_key = ProductService.CATEGORY_CACHE_KEY.format(id=category_id)
        cached_data = cache.get(cache_key)
        ttl = cache.ttl(cache_key)

        return {
            'is_cached': cached_data is not None,
            'cache_key': cache_key,
            'ttl_remaining': ttl if ttl > 0 else 0,
            'product_count': len(cached_data.get('products', [])) if cached_data else 0,
            'cached_at': cached_data.get('cached_at') if cached_data else None,
        }
