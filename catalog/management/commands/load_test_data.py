from django.core.management.base import BaseCommand
from django.core.management import call_command
from catalog.models import Category, Product

class Command(BaseCommand):
    help = 'Загружает тестовые данные из фикстур'

    def handle(self, *args, **options):
        # Очищаем существующие данные
        Product.objects.all().delete()
        Category.objects.all().delete()
        self.stdout.write('Существующие данные удалены')

        # Загружаем фикстуры
        try:
            call_command('loaddata', 'categories.json', verbosity=0)
            call_command('loaddata', 'products.json', verbosity=0)
            self.stdout.write(self.style.SUCCESS('Тестовые данные успешно загружены'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка: {e}'))
