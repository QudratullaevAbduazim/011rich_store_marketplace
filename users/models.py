from django.db import models
from products.models import Product
from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):
    phone_number = models.CharField(max_length=15, unique=True)
    image = models.ImageField(upload_to='images/', blank=True, null=True)
    address = models.CharField(max_length=50)
    
    def __str__(self):
        return self.username
    


class Cart(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='carts')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username}'s cart ({self.id})"
    
    def total_price(self):
        return sum(i.total.price() for i in self.items.all()) 
    
    
class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    size = models.CharField(max_length=10, blank=True, null=True)
    colour = models.CharField(max_length=20, blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        label = f"{self.product.title} - {self.quantity}"
        if self.size or self.colour:
            label += f" ({self.size or '-'} / {self.colour or '-'})"
        return label
    

    def total_price(self):
        price = self.product.disc_price if self.product.disc_price is not None else self.product.price
        return price * self.quantity

    def save(self, *args, **kwargs):
        if self.quantity < 1:
            self.quantity = 1
        super().save(*args, **kwargs)
        


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Kutilmoqda'),
        ('processing', 'Jarayonda'),
        ('shipped', 'Yuborildi'),
        ('delivered', 'Yetkazildi'),
    ]
    PAYMENT_CHOICES = [
        ('cash', 'Naqd pul'),
        ('card', 'Plastik karta'),
        ('payme', 'Payme'),
        ('click', 'Click'),
    ]
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='orders')
    cart = models.ForeignKey(Cart, on_delete=models.SET_NULL, related_name='orders', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='cash')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def save(self, *args, **kwargs):
        if self.pk:
            self.total = sum(i.total_price() for i in self.order_items.all())
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order {self.id} - {self.user.username}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    size = models.CharField(max_length=10, blank=True, null=True)
    colour = models.CharField(max_length=20, blank=True, null=True)

    def total_price(self):
        price = self.product.disc_price if self.product.disc_price is not None else self.product.price
        return price * self.quantity

    def __str__(self):
        label = f"{self.product.title} - {self.quantity}"
        if self.size or self.colour:
            label += f" ({self.size or '-'} / {self.colour or '-'})"
        return label


class Wishlist(models.Model):
    product = models.ForeignKey("products.Product", on_delete=models.CASCADE)
    author = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Wishlist item by ' + str(self.author.username)

    class Meta:
        ordering = ['-updated_at']


class Card(models.Model):
    user = models.ForeignKey(CustomUser,on_delete=models.CASCADE)
    number=models.CharField(max_length=12)
    name = models.CharField(max_length=60)
    type =models.CharField(max_length=60)

    def __str__(self):
        return f"{self.name} - {self.number}"