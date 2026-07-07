from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from .models import User


def register(request):
    """
    Регистрация пользователя
    Обрабатывает все потенциальные ошибки
    """
    # Если пользователь уже авторизован, перенаправляем на список товаров
    if request.user.is_authenticated:
        return redirect('product_list')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                # Создаем пользователя
                user = form.save()

                # Отправляем приветственное письмо
                try:
                    send_mail(
                        subject='Добро пожаловать в наш магазин!',
                        message=f"""
Здравствуйте, {user.get_full_name() or user.email}!

Благодарим вас за регистрацию в нашем интернет-магазине.
Ваш аккаунт успешно создан.

Данные вашего аккаунта:
Email: {user.email}
Имя: {user.get_full_name() or 'Не указано'}
Страна: {user.country or 'Не указана'}

Вы можете войти в систему используя ваш email и пароль.

С уважением,
Команда интернет-магазина
                        """,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[user.email],
                        fail_silently=False,
                    )
                    messages.success(request, 'Регистрация успешно завершена! Проверьте вашу почту для подтверждения.')
                except Exception as e:
                    # Логируем ошибку отправки письма
                    print(f"Error sending email: {e}")
                    messages.warning(request, 'Регистрация завершена, но не удалось отправить приветственное письмо.')

                # Авторизуем пользователя после регистрации
                login(request, user)
                messages.success(request, f'Добро пожаловать, {user.get_full_name() or user.email}!')
                return redirect('product_list')

            except Exception as e:
                # Обработка ошибок создания пользователя
                messages.error(request, f'Ошибка при регистрации: {str(e)}')
        else:
            # Вывод ошибок формы
            for field, errors in form.errors.items():
                field_label = form.fields[field].label or field
                for error in errors:
                    messages.error(request, f'{field_label}: {error}')
    else:
        form = UserRegistrationForm()

    return render(request, 'users/register.html', {'form': form})


def user_login(request):
    """
    Авторизация пользователя по email и паролю
    """
    # Если пользователь уже авторизован, перенаправляем
    if request.user.is_authenticated:
        return redirect('product_list')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')

            # Аутентификация по email
            user = authenticate(request, username=email, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, {user.get_full_name() or user.email}!')

                # Перенаправление на страницу, которую запрашивал пользователь
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('product_list')
            else:
                messages.error(request, 'Неверный email или пароль')
        else:
            # Вывод ошибок формы
            for field, errors in form.errors.items():
                for error in errors:
                    if field == '__all__':
                        messages.error(request, error)
                    else:
                        field_label = form.fields[field].label or field
                        messages.error(request, f'{field_label}: {error}')
    else:
        form = UserLoginForm()

    return render(request, 'users/login.html', {'form': form})


def user_logout(request):
    """Выход пользователя"""
    logout(request)
    messages.info(request, 'Вы успешно вышли из системы')
    return redirect('product_list')


@login_required
def profile(request):
    """
    Профиль пользователя с возможностью редактирования
    """
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Профиль успешно обновлен!')
                return redirect('profile')
            except Exception as e:
                messages.error(request, f'Ошибка при обновлении профиля: {str(e)}')
        else:
            for field, errors in form.errors.items():
                field_label = form.fields[field].label or field
                for error in errors:
                    messages.error(request, f'{field_label}: {error}')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'users/profile.html', {
        'form': form,
        'user': request.user
    })
