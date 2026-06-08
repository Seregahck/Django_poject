from django.views.generic import ListView, DetailView, TemplateView
from django.shortcuts import render
from .models import Product


class HomeListView(ListView):
    """Контроллер главной страницы на CBV"""
    model = Product
    template_name = 'catalog/home.html'
    context_object_name = 'products'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Главная страница'
        return context


class ProductDetailView(DetailView):
    """Контроллер страницы товара на CBV"""
    model = Product
    template_name = 'catalog/product_detail.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.object.name
        return context


class ContactTemplateView(TemplateView):
    """Контроллер страницы контактов на CBV"""
    template_name = 'catalog/contacts.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Контакты'
        return context

    def post(self, request, *args, **kwargs):
        """Обработка POST-запроса из формы контактов"""
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        print(f"Сообщение от {name} ({email}): {message}")

        context = self.get_context_data(**kwargs)
        return self.render_to_response(context)

