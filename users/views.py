from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from products.models import Product
from .models import Cart, CartItem, Wishlist
# Create your views here.

User = get_user_model()

class RegisterView(View):
    def get(self, request):
        return render(request, 'users/register.html')

    def post(self, request):
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        if password1 != password2:
            messages.error(request, "Parollar mos emas.")
            return render(request, 'users/register.html')

        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            messages.error(request, "Bu email allaqachon ro'yxatdan o'tgan.")
            return render(request, 'users/register.html')

        if User.objects.filter(phone_number=phone).exists():
            messages.error(request, "Bu telefon raqam allaqachon ro'yxatdan o'tgan.")
            return render(request, 'users/register.html')

        User.objects.create_user(
            username=email,
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone,
            address="",
            password=password1,
        )
        messages.success(request, "Ro'yxatdan o'tish muvaffaqiyatli. Endi kirishingiz mumkin.")
        return redirect('users:login')

class LoginView(View):
    def get(self, request):
        return render(request, 'users/login.html')

    def post(self, request):
        email_or_username = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        user = authenticate(request, username=email_or_username, password=password)
        if user is None:
            try:
                user_obj = User.objects.get(email=email_or_username)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is None:
            messages.error(request, "Email yoki parol noto'g'ri.")
            return render(request, 'users/login.html')

        login(request, user)
        next_url = request.GET.get('next') or request.POST.get('next')
        if next_url:
            joiner = '&' if '?' in next_url else '?'
            return redirect(f"{next_url}{joiner}pl=1")
        return redirect('/?pl=1')


class ProfileView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        return render(request, 'users/profile.html')

    def post(self, request):
        user = request.user
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        image = request.FILES.get('image')

        if not first_name or not last_name or not email:
            messages.error(request, "Ism, familiya va email majburiy.")
            return redirect('users:profile')

        email_exists = User.objects.exclude(id=user.id).filter(email=email).exists()
        username_exists = User.objects.exclude(id=user.id).filter(username=email).exists()
        if email_exists or username_exists:
            messages.error(request, "Bu email allaqachon band.")
            return redirect('users:profile')

        if phone:
            phone_exists = User.objects.exclude(id=user.id).filter(phone_number=phone).exists()
            if phone_exists:
                messages.error(request, "Bu telefon raqam allaqachon band.")
                return redirect('users:profile')

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.username = email
        user.address = address
        if phone:
            user.phone_number = phone
        if image:
            user.image = image
        user.save()

        messages.success(request, "Profil muvaffaqiyatli yangilandi.")
        return redirect('users:profile')




#savatga qoshish
@login_required(login_url='login')
def add_to_cart(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product
        )
        if not created:
            cart_item.quantity += int(request.POST.get('quantity', 1))
        else:
            cart_item.quantity = int(request.POST.get('quantity', 1))
        cart_item.save()

    return redirect('cart')


#savat
@login_required
def cart_view(request):
    cart,created = Cart.objects.get_or_create(user=request.user)
    cart_items = cart.items.all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render(request, 'payments/cart.html', {'cart_items': cart_items, 'total': total})


#savatdan ochirish bittani
@login_required
def remove_cart_item(request, item_id):
    item = get_object_or_404(CartItem, id=item_id)
    item.delete()
    return redirect('cart')

#savatni clear qilish
def clear_cart(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart.items.all().delete()
    return redirect('cart')


class AddRemoveWishlistView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        print(product_id)

        wishlist_item = Wishlist.objects.filter(
            author=request.user,
            product=product
        )

        if wishlist_item.exists():
            wishlist_item.delete()
            messages.info(request, "Wishlistdan olib tashlandi")
        else:
            Wishlist.objects.create(
                author=request.user,
                product=product
            )
            messages.success(request, "Wishlistga qoshildi")

        return redirect(request.META.get("HTTP_REFERER", "dashboard:dashboard"))

    def get(self, request, product_id):
        return self.post(request, product_id)

class WishlistView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        wishlists = Wishlist.objects.filter(author=request.user)
        q = request.GET.get('q', '').strip()
        if q:
            wishlists = wishlists.filter(product__title__icontains=q)
        return render(request, 'products/wishlist.html', {"wishlists": wishlists})

@login_required
def logout_view(request):
    logout(request)
    return redirect('/?pl=1')
