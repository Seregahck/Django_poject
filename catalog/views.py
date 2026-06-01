from django.shortcuts import render, get_object_or_404
from .models import Product  # ✅ импортируем модель


def home(request):
    """Контроллер главной страницы"""
    products = Product.objects.all()  # ✅ вместо статического списка

    context = {
        'title': 'Главная страница',
        'products': products,
    }
    return render(request, 'catalog/home.html', context)


def product_detail(request, pk):
    """Контроллер страницы товара"""
    product = get_object_or_404(Product, pk=pk)  # ✅ извлекаем объект через ORM

    context = {
        'title': product.name,
        'product': product,
    }
    return render(request, 'catalog/product_detail.html', context)


def contacts(request):
    """Контроллер страницы контактов"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        # Здесь можно добавить отправку письма или сохранение в БД
        print(f"Сообщение от {name} ({email}): {message}")

    return render(request, 'catalog/contacts.html', {'title': 'Контакты'})
