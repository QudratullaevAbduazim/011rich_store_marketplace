from django.urls import path
from .views import CompareView, ProductDetailView, ProductListView, AddToCartView

app_name = 'products'


urlpatterns = [
    path('products/', ProductListView.as_view(), name='product_list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product_detail'),
    path('products/<int:pk>/add-to-cart/', AddToCartView.as_view(), name='add_to_cart'),
    path('products/compare/', CompareView.as_view(), name='compare'),
]
