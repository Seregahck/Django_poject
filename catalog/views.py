from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView

from .forms import ProductForm
from .models import Product


class ProductMixin:
    model = Product
    form_class = ProductForm
    success_url = reverse_lazy('product_list')


class OwnerOrModeratorMixin(UserPassesTestMixin):
    """Изменять/удалять может владелец или пользователь с правом can_unpublish_product."""

    def test_func(self):
        product = self.get_object()
        user = self.request.user
        return (
            product.owner == user
            or user.has_perm('catalog.can_unpublish_product')
        )


class ProductDetailView(DetailView):
    model = Product
    template_name = 'catalog/product_detail.html'
    context_object_name = 'product'


class ProductListView(ListView):
    model = Product
    template_name = 'catalog/product_list.html'
    context_object_name = 'products'
    ordering = ['-created_at']
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        return queryset


class ProductCreateView(LoginRequiredMixin, ProductMixin, CreateView):
    template_name = 'catalog/product_form.html'

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, 'Продукт успешно создан!')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Пожалуйста, исправьте ошибки в форме.')
        return super().form_invalid(form)


class ProductUpdateView(LoginRequiredMixin, OwnerOrModeratorMixin, ProductMixin, UpdateView):
    template_name = 'catalog/product_form.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Продукт успешно обновлен!')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Пожалуйста, исправьте ошибки в форме.')
        return super().form_invalid(form)


class ProductDeleteView(LoginRequiredMixin, OwnerOrModeratorMixin, DeleteView):
    model = Product
    template_name = 'catalog/product_confirm_delete.html'
    success_url = reverse_lazy('product_list')

    def delete(self, request, *args, **kwargs):
        product = self.get_object()
        product_name = product.name
        response = super().delete(request, *args, **kwargs)
        messages.success(request, f'Продукт "{product_name}" успешно удален!')
        return response
