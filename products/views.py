from django.db.models import Count, Q, Avg
from django.shortcuts import render
from django.views import View
from .models import Category, Product, ProductImage
from users.models import Wishlist, Cart, CartItem
from products.models import ProductVariant
from comments.models import Comment
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin

# Create your views here.


class ProductListView(View):
    def get(self, request):
        q = request.GET.get('q', '').strip()
        raw_category_ids = request.GET.getlist('category')
        category_ids = [cid for cid in raw_category_ids if cid.isdigit()]
        price_min_raw = request.GET.get('price_min', '')
        price_max_raw = request.GET.get('price_max', '')
        sort = request.GET.get('sort', '')

        products = Product.objects.all()
        if q:
            products = products.filter(
                Q(title__icontains=q) |
                Q(desc__icontains=q) |
                Q(category__name__icontains=q)
            )

        if category_ids:
            products = products.filter(category_id__in=category_ids)

        price_min_value = None
        price_max_value = None
        if price_min_raw:
            try:
                price_min_value = int(price_min_raw)
            except ValueError:
                price_min_value = None

        if price_max_raw:
            try:
                price_max_value = int(price_max_raw)
            except ValueError:
                price_max_value = None

        if price_min_value is not None:
            products = products.filter(price__gte=price_min_value)
        if price_max_value is not None:
            products = products.filter(price__lte=price_max_value)

        if sort == 'new':
            products = products.order_by('-id')
        elif sort == 'price_asc':
            products = products.order_by('price')
        elif sort == 'price_desc':
            products = products.order_by('-price')

        categories = Category.objects.annotate(product_count=Count('products'))
        context = {
            'products': products,
            'categories': categories,
            'q': q,
            'selected_categories': [str(cid) for cid in category_ids],
            'selected_price_min': price_min_value,
            'selected_price_max': price_max_value,
            'selected_sort': sort,
            'wishlist_ids': set(),
        }
        if request.user.is_authenticated:
            context['wishlist_ids'] = set(
                Wishlist.objects.filter(author=request.user).values_list('product_id', flat=True)
            )
        return render(request, 'products/products.html', context)


class ProductDetailView(View):
    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        images = ProductImage.objects.filter(product=product)
        variants = product.variants.all()
        sizes = sorted({v.size for v in variants if v.size})
        colours = sorted({v.colour for v in variants if v.colour})
        related = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]
        wishlist_ids = set()
        comments = Comment.objects.filter(product=product).select_related('user').order_by('-id')
        rating_stats = comments.aggregate(avg=Avg('rating'), count=Count('id'))
        avg_rating = rating_stats['avg'] or 0
        rating_count = rating_stats['count'] or 0
        user_comment = None
        if request.user.is_authenticated:
            wishlist_ids = set(
                Wishlist.objects.filter(author=request.user).values_list('product_id', flat=True)
            )
            user_comment = comments.filter(user=request.user).first()
        return render(request, 'products/product_detail.html', {
            'product': product,
            'images': images,
            'variants': variants,
            'sizes': sizes,
            'colours': colours,
            'related_products': related,
            'wishlist_ids': wishlist_ids,
            'comments': comments,
            'avg_rating': avg_rating,
            'rating_count': rating_count,
            'user_comment': user_comment,
        })


class AddToCartView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        size = request.POST.get('size', '').strip()
        colour = request.POST.get('colour', '').strip()
        try:
            quantity = int(request.POST.get('quantity', 1))
        except ValueError:
            quantity = 1
        if quantity < 1:
            quantity = 1

        has_variants = ProductVariant.objects.filter(product=product).exists()
        if has_variants:
            if not size or not colour:
                messages.error(request, "Variant tanlang.")
                return redirect('products:product_detail', pk=product.id)
            variant = ProductVariant.objects.filter(product=product, size=size, colour=colour).first()
            if not variant or variant.quantity < quantity:
                messages.error(request, "Tanlangan variantda yetarli mahsulot yo'q.")
                return redirect('products:product_detail', pk=product.id)
        else:
            if product.quantity < quantity:
                messages.error(request, "Mavjud mahsulot sonidan ko'p tanlab bo'lmaydi.")
                return redirect('products:product_detail', pk=product.id)

        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            size=size or None,
            colour=colour or None,
        )
        if created:
            new_qty = quantity
        else:
            new_qty = cart_item.quantity + quantity

        if has_variants:
            # re-check against variant stock using total in cart
            if not variant or variant.quantity < new_qty:
                messages.error(request, "Tanlangan variantda yetarli mahsulot yo'q.")
                return redirect('products:product_detail', pk=product.id)
        else:
            if product.quantity < new_qty:
                messages.error(request, "Mavjud mahsulot sonidan ko'p tanlab bo'lmaydi.")
                return redirect('products:product_detail', pk=product.id)

        cart_item.quantity = new_qty
        cart_item.save()

        messages.success(request, "Mahsulot savatga qo'shildi.")
        return redirect('payments:cart')


class CompareView(View):
    def get(self, request):
        return render(request, 'products/compare.html')
