from django.urls import path

from .views import (
    CartView,
    CheckoutView,
    OrdersView,
    OrderSuccessView,
    OrderSuccesView,
    UserPaymentView
)

app_name = 'payments'

urlpatterns = [
    path('cart/', CartView.as_view(), name='cart'),
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('orders/', OrdersView.as_view(), name='orders'),
    path('order-success/', OrderSuccessView.as_view(), name='order_success'),
    path('order-succes/', OrderSuccesView.as_view(), name='order_succes'),
    path('payment/', UserPaymentView.as_view(), name='payment'),
    path('payment/<int:order_id>/', UserPaymentView.as_view(), name='payment_by_order'),
]
