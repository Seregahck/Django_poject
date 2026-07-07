from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from django.contrib.auth import authenticate
from .models import User
import re


class UserRegistrationForm(UserCreationForm):
    """Форма регистрации пользователя"""

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите email',
            'id': 'id_email'
        }),
        error_messages={
            'required': 'Email обязателен для заполнения',
            'invalid': 'Введите корректный email адрес'
        }
    )

    password1 = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль (мин. 8 символов)',
            'id': 'id_password1'
        }),
        error_messages={
            'required': 'Пароль обязателен для заполнения',
        }
    )

    password2 = forms.CharField(
        label='Подтверждение пароля',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Подтвердите пароль',
            'id': 'id_password2'
        }),
        error_messages={
            'required': 'Подтверждение пароля обязательно',
        }
    )

    first_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Имя'
        })
    )

    last_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Фамилия'
        })
    )

    phone_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Номер телефона (например: +7 999 123-45-67)'
        })
    )

    country = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Страна'
        })
    )

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'phone_number', 'country', 'password1', 'password2')

    def clean_email(self):
        """Проверка уникальности email"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('Пользователь с таким email уже существует')
        return email

    def clean_phone_number(self):
        """Валидация номера телефона"""
        phone = self.cleaned_data.get('phone_number')
        if phone:
            # Разрешаем различные форматы номеров
            phone_pattern = re.compile(r'^[\+\d\s\-\(\)]{5,20}$')
            if not phone_pattern.match(phone):
                raise ValidationError('Введите корректный номер телефона')
        return phone

    def clean_password2(self):
        """Проверка совпадения паролей и сложности"""
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise ValidationError('Пароли не совпадают')

        if password1 and len(password1) < 8:
            raise ValidationError('Пароль должен содержать минимум 8 символов')

        return password2

    def save(self, commit=True):
        """Сохранение пользователя с установкой пароля"""
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        # Устанавливаем username = email для совместимости
        user.username = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    """Форма авторизации пользователя по email"""

    username = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите email',
            'id': 'id_username'
        }),
        error_messages={
            'required': 'Введите email',
            'invalid': 'Введите корректный email'
        }
    )

    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль',
            'id': 'id_password'
        }),
        error_messages={
            'required': 'Введите пароль'
        }
    )

    error_messages = {
        'invalid_login': 'Неверный email или пароль',
        'inactive': 'Учетная запись не активна',
    }

    def clean(self):
        """Обработка ошибок аутентификации"""
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')

        if username and password:
            self.user_cache = authenticate(self.request, username=username, password=password)
            if self.user_cache is None:
                raise ValidationError(
                    self.error_messages['invalid_login'],
                    code='invalid_login',
                )
            else:
                self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data


class UserProfileForm(forms.ModelForm):
    """Форма редактирования профиля пользователя"""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'phone_number', 'country', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Имя'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Фамилия'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Номер телефона'
            }),
            'country': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Страна'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone:
            phone_pattern = re.compile(r'^[\+\d\s\-\(\)]{5,20}$')
            if not phone_pattern.match(phone):
                raise ValidationError('Введите корректный номер телефона')
        return phone
    