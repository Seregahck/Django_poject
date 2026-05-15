from django.shortcuts import render


def home(request):
    """Контроллер главной страницы"""
    context = {
        'title': 'Главная страница',
        'products': [
            {'name': 'Товар 1', 'price': 1000},
            {'name': 'Товар 2', 'price': 2000},
        ]
    }
    return render(request, 'catalog/home.html', context)


def contacts(request):
    """Контроллер страницы контактов"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        # Здесь можно добавить отправку письма или сохранение в БД
        print(f"Сообщение от {name} ({email}): {message}")

    return render(request, 'catalog/contacts.html', {'title': 'Контакты'})