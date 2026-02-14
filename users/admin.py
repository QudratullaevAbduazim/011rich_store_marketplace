from django.contrib import admin
from .models import CustomUser, Cart, Card, CartItem, Order, OrderItem, Wishlist
# Register your models here.


admin.site.register(CustomUser)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Wishlist)
admin.site.register(Card)
