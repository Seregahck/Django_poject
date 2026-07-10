from django.core.management.base import BaseCommand
from catalog.models import Category, Product
import json
import os
import chardet


class Command(BaseCommand):
    help = 'Загружает тестовые данные из фикстур с корректными связями'

    def detect_encoding(self, file_path):
        """Определяет кодировку файла"""
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            return result['encoding']

    def load_json_with_encoding(self, file_path):
        """Загружает JSON файл с автоматическим определением кодировки"""
        # Пробуем разные кодировки
        encodings = ['utf-8', 'cp1251', 'cp866', 'latin-1']

        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return json.load(f)
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue

        # Если ничего не помогло, используем detect
        detected_encoding = self.detect_encoding(file_path)
        with open(file_path, 'r', encoding=detected_encoding) as f:
            return json.load(f)

    def handle(self, *args, **options):
        # 1. Очищаем данные
        Product.objects.all().delete()
        Category.objects.all().delete()
        self.stdout.write(self.style.SUCCESS('✓ Существующие данные удалены'))

        # 2. Проверяем существование файлов фикстур
        fixtures_path = os.path.join('catalog', 'fixtures')
        categories_file = os.path.join(fixtures_path, 'categories.json')
        products_file = os.path.join(fixtures_path, 'products.json')

        if not os.path.exists(categories_file):
            self.stdout.write(self.style.ERROR(f'❌ Файл не найден: {categories_file}'))
            self.stdout.write('Создайте фикстуры командой:')
            self.stdout.write(
                'python manage.py dumpdata catalog.Category --output catalog/fixtures/categories.json --indent=4')
            return

        if not os.path.exists(products_file):
            self.stdout.write(self.style.ERROR(f'❌ Файл не найден: {products_file}'))
            self.stdout.write('Создайте фикстуры командой:')
            self.stdout.write(
                'python manage.py dumpdata catalog.Product --output catalog/fixtures/products.json --indent=4')
            return

        # 3. Загружаем категории
        category_map = {}
        try:
            categories_data = self.load_json_with_encoding(categories_file)
            self.stdout.write(f'Найдено категорий в фикстуре: {len(categories_data)}')

            for item in categories_data:
                category = Category.objects.create(
                    name=item['fields']['name'],
                    description=item['fields']['description']
                )
                category_map[item['pk']] = category.id
                self.stdout.write(f'  ✓ Создана категория: {category.name}')

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка при загрузке категорий: {e}'))
            return

        # 4. Загружаем продукты
        try:
            products_data = self.load_json_with_encoding(products_file)
            self.stdout.write(f'\nНайдено продуктов в фикстуре: {len(products_data)}')

            for item in products_data:
                old_category_id = item['fields']['category']
                new_category_id = category_map.get(old_category_id)

                if new_category_id:
                    product = Product.objects.create(
                        name=item['fields']['name'],
                        description=item['fields']['description'],
                        price=item['fields']['price'],
                        category_id=new_category_id,
                    )
                    self.stdout.write(f'  ✓ Создан продукт: {product.name} -> {product.category.name}')
                else:
                    self.stdout.write(self.style.WARNING(
                        f'  ⚠ Категория с ID {old_category_id} не найдена для продукта {item["fields"]["name"]}'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка при загрузке продуктов: {e}'))
            return

        # 5. Результат
        self.stdout.write(self.style.SUCCESS('\n=== ИТОГО ЗАГРУЖЕНО ==='))
        self.stdout.write(f'Категорий: {Category.objects.count()}')
        self.stdout.write(f'Продуктов: {Product.objects.count()}')

        # 6. Показываем связи
        if Category.objects.count() > 0 and Product.objects.count() > 0:
            self.stdout.write(self.style.SUCCESS('\n=== ПРОВЕРКА СВЯЗЕЙ ==='))
            products = Product.objects.select_related('category').all()
            for product in products:
                self.stdout.write(f'✓ {product.name} -> {product.category.name}')
        else:
            self.stdout.write(self.style.WARNING('\n⚠ Нет данных для проверки связей'))