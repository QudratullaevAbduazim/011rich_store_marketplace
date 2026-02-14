from django.urls import path

from payments.views import UserPaymentView
from .views import LoginView, ProfileView, RegisterView, AddRemoveWishlistView, WishlistView, logout_view

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', logout_view, name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('addremovewishlist/<int:product_id>', AddRemoveWishlistView.as_view(), name='addremovewishlist'),
    path('wishlists/', WishlistView.as_view(), name='wishlists'),
]
