from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from .forms import UserRegistrationForm, UserLoginForm
from django.contrib.auth.decorators import login_required


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()

            # Отправка приветственного письма
            subject = 'Добро пожаловать в наш магазин!'
            message = f'''
Здравствуйте, {user.username}!

Благодарим вас за регистрацию в нашем интернет-магазине.
Мы рады видеть вас среди наших покупателей!

С уважением,
Команда магазина
            '''
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL or 'noreply@shop.com',
                [user.email],
                fail_silently=True,
            )

            messages.success(request, 'Регистрация прошла успешно! Войдите в систему.')
            return redirect('users:login')
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


@login_required
def profile(request):
    return render(request, 'users/profile.html', {'user': request.user})


def user_login(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}!')
            return redirect('catalog:product_list')
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})


def user_logout(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы')
    return redirect('catalog:product_list')
