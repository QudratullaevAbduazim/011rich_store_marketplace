from django.urls import path
from .views import *

app_name = 'dashboard'

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),
    path('about/', AboutView.as_view(), name='about'),
    path('contact/', ContactView.as_view(), name='contact'),
    path('admin-pannel/', AdminPannelView.as_view(), name='admin-pannel'),
    path('add-product/', AddProductView.as_view(), name='add-product'),
    path('update-product/<int:id>', UpdateProductView.as_view(), name='update-product'),
    path('delete-product/<int:id>', DeleteProductView.as_view(), name='delete-product'),
    path('update-order-status/<int:id>', UpdateOrderStatusView.as_view(), name='update-order-status'),
    path('admin-orders/', AdminOrdersView.as_view(), name='admin-orders'),
    path('admin-stats/', AdminStatsView.as_view(), name='admin-stats'),
    path('admin-products/', AdminProductsView.as_view(), name='admin-products'),
    path('add-category/', AddCategoryView.as_view(), name='add-category'),
    path('add-card/', AddCardView.as_view(), name='add-card'),
    path('update-card/<int:id>/', UpdateCardView.as_view(), name='update-card'),

]
