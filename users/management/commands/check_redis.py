from django.core.management.base import BaseCommand
from django.core.cache import cache


class Command(BaseCommand):
    help = 'Проверка работы Redis'

    def handle(self, *args, **options):
        try:
            # Тестовый ключ
            test_key = 'test_redis'
            test_value = 'Hello Redis!'

            # Запись
            cache.set(test_key, test_value, timeout=60)
            self.stdout.write(f"✅ Записано: {test_key} = {test_value}")

            # Чтение
            result = cache.get(test_key)
            self.stdout.write(f"✅ Прочитано: {test_key} = {result}")

            # Удаление
            cache.delete(test_key)
            self.stdout.write("✅ Ключ удален")

            self.stdout.write(self.style.SUCCESS("✅ Redis работает корректно!"))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Ошибка: {e}"))
