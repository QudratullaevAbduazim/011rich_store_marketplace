from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.db import transaction, models
from decimal import Decimal, InvalidOperation
from products.models import Product, Category, ProductImage, ProductVariant
from users.models import Order, Card
from django.utils import timezone
import json
from datetime import timedelta


def _parse_variants(raw):
    lines = [l.strip() for l in raw.splitlines() if l.strip()]
    variants = []
    for line in lines:
        parts = [p.strip() for p in line.split(',')]
        if len(parts) != 3:
            continue
        v_size, v_colour, v_qty = parts
        try:
            v_qty = int(v_qty)
        except ValueError:
            continue
        if v_qty < 0:
            v_qty = 0
        variants.append({
            "size": v_size,
            "colour": v_colour,
            "quantity": v_qty,
        })
    return variants


def _get_next_url(request, fallback):
    next_url = request.POST.get('next', '')
    if next_url and next_url.startswith('/'):
        return next_url
    return fallback


def _pop_add_product_feedback(request):
    return {
        'add_product_errors': request.session.pop('add_product_errors', {}),
        'add_product_form': request.session.pop('add_product_form', {}),
    }


#dashboard
class DashboardView(View):
    def get(self, request):
        all_products = Product.objects.all()
        categories = Category.objects.all().order_by('-id')
        latest_products = Product.objects.all().order_by('-id')[:4]
        
        
        category_id = request.GET.get('category')
        selected_category_name = None
        if category_id:
            all_products = Product.objects.filter(category_id=category_id)
            try:
                selected_category_name = Category.objects.get(id=category_id).name
            except Category.DoesNotExist:
                selected_category_name = None
        context = {
            'all_products': all_products,
            'latest_products': latest_products,
            'categories': categories,
            'selected_category': int(category_id) if category_id else None,
            'selected_category_name': selected_category_name,
        }
        return render(request, 'dashboard/home.html', context)


class AboutView(View):
    def get(self, request):
        return render(request, 'dashboard/about.html')


class ContactView(View):
    def get(self, request):
        return render(request, 'dashboard/contact.html')


class AdminPannelView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def get(self,request):
        products = Product.objects.all()
        categories = Category.objects.all().order_by('-id')
        total_products=len(products)
        total_orders = Order.objects.count()
        variants = ProductVariant.objects.filter(product__in=products)
        variant_map = {}
        for v in variants:
            variant_map.setdefault(v.product_id, []).append(v)
        for product in products:
            product.variant_lines = "\n".join(
                f"{v.size},{v.colour},{v.quantity}" for v in variant_map.get(product.id, [])
            )
            if not product.variant_lines:
                product.variant_lines = f"-,-,{product.quantity}"
            variant_list = [
                {"size": v.size, "colour": v.colour, "quantity": v.quantity}
                for v in variant_map.get(product.id, [])
            ]
            if not variant_list:
                variant_list = [{
                    "size": "-",
                    "colour": "-",
                    "quantity": product.quantity,
                }]
            product.variant_json = json.dumps(variant_list)

        staff_card = Card.objects.filter(user__is_staff=True).order_by('-id').first()
        context = {
            'products': products,
            'categories': categories,
            'total_products': total_products,
            'total_orders': total_orders,
            'staff_card': staff_card,
        }
        context.update(_pop_add_product_feedback(request))
        return render(request,'dashboard/dashboard.html',context)


class AdminProductsView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def get(self, request):
        products = Product.objects.all()
        categories = Category.objects.all().order_by('-id')
        variants = ProductVariant.objects.filter(product__in=products)
        variant_map = {}
        for v in variants:
            variant_map.setdefault(v.product_id, []).append(v)
        for product in products:
            product.variant_lines = "\n".join(
                f"{v.size},{v.colour},{v.quantity}" for v in variant_map.get(product.id, [])
            )
            if not product.variant_lines:
                product.variant_lines = f"-,-,{product.quantity}"
            variant_list = [
                {"size": v.size, "colour": v.colour, "quantity": v.quantity}
                for v in variant_map.get(product.id, [])
            ]
            if not variant_list:
                variant_list = [{
                    "size": "-",
                    "colour": "-",
                    "quantity": product.quantity,
                }]
            product.variant_json = json.dumps(variant_list)

        context = {
            'products': products,
            'categories': categories,
        }
        context.update(_pop_add_product_feedback(request))
        return render(request, 'dashboard/admin_products.html', context)


class UpdateOrderStatusView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def _deduct_order_stock(self, order):
        for item in order.order_items.select_related('product').all():
            product = item.product

            if item.size or item.colour:
                variant = ProductVariant.objects.select_for_update().filter(
                    product=product,
                    size=item.size or "",
                    colour=item.colour or "",
                ).first()
                if not variant or variant.quantity < item.quantity:
                    return f"{product.title} ({item.size or '-'} / {item.colour or '-'}) uchun yetarli mahsulot yo'q."
                variant.quantity -= item.quantity
                variant.save(update_fields=['quantity'])
                total_qty = ProductVariant.objects.filter(product=product).aggregate(
                    total=models.Sum('quantity')
                )['total'] or 0
                product.quantity = total_qty
                product.save(update_fields=['quantity'])
            else:
                product = Product.objects.select_for_update().get(id=product.id)
                if product.quantity < item.quantity:
                    return f"{product.title} uchun yetarli mahsulot yo'q."
                product.quantity -= item.quantity
                product.save(update_fields=['quantity'])
        return None

    def post(self, request, id):
        order = get_object_or_404(Order.objects.prefetch_related('order_items__product'), id=id)
        status = request.POST.get('status')
        valid_status = {key for key, _ in Order.STATUS_CHOICES}
        if status not in valid_status:
            return redirect(_get_next_url(request, 'dashboard:admin-orders'))

        should_deduct = order.status == 'pending' and status != 'pending'
        if should_deduct:
            with transaction.atomic():
                locked_order = Order.objects.select_for_update().get(id=order.id)
                stock_error = self._deduct_order_stock(locked_order)
                if stock_error:
                    messages.error(request, stock_error)
                    return redirect(_get_next_url(request, 'dashboard:admin-orders'))
                locked_order.status = status
                locked_order.save(update_fields=['status'])
        else:
            order.status = status
            order.save(update_fields=['status'])

        return redirect(_get_next_url(request, 'dashboard:admin-orders'))


class AdminOrdersView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def get(self, request):
        orders = Order.objects.select_related('user').prefetch_related(
            'order_items__product',
            'payment',
        ).order_by('-id')
        for order in orders:
            order.payment_obj = getattr(order, 'payment', None)
        return render(request, 'dashboard/admin_orders.html', {
            'orders': orders,
            'status_choices': Order.STATUS_CHOICES,
        })


class AdminStatsView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def get(self, request):
        now = timezone.now()
        last_7 = now - timedelta(days=7)
        prev_7 = now - timedelta(days=14)

        total_orders = Order.objects.count()
        last_7_count = Order.objects.filter(created_at__gte=last_7).count()
        prev_7_count = Order.objects.filter(created_at__gte=prev_7, created_at__lt=last_7).count()
        growth = 0
        if prev_7_count > 0:
            growth = round(((last_7_count - prev_7_count) / prev_7_count) * 100, 1)

        status_counts = {key: 0 for key, _ in Order.STATUS_CHOICES}
        for key, _ in Order.STATUS_CHOICES:
            status_counts[key] = Order.objects.filter(status=key).count()

        months = []
        month_counts = []
        for i in range(5, -1, -1):
            month_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
            month_end = (month_start + timedelta(days=32)).replace(day=1)
            count = Order.objects.filter(created_at__gte=month_start, created_at__lt=month_end).count()
            months.append(month_start.strftime('%b'))
            month_counts.append(count)

        max_month = max(month_counts) if month_counts else 1
        month_data = []
        for label, count in zip(months, month_counts):
            percent = 0
            if max_month:
                percent = round((count / max_month) * 100, 1)
            month_data.append({'label': label, 'count': count, 'percent': percent})

        context = {
            'total_orders': total_orders,
            'last_7_count': last_7_count,
            'prev_7_count': prev_7_count,
            'growth': growth,
            'status_counts': status_counts,
            'month_data': month_data,
        }
        return render(request, 'dashboard/statistic.html', context)



class AddProductView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def post(self, request):
        next_url = _get_next_url(request, 'dashboard:admin-products')

        title = (request.POST.get('title') or '').strip()
        desc = (request.POST.get('desc') or '').strip()
        price_raw = (request.POST.get('price') or '').strip()
        disc_price_raw = (request.POST.get('disc_price') or '').strip()
        category_id = (request.POST.get('category') or '').strip()
        image = request.FILES.get('image')
        variants_raw = (request.POST.get('variants') or '').strip()

        images = request.FILES.getlist('images')

        form_data = {
            'title': title,
            'desc': desc,
            'price': price_raw,
            'disc_price': disc_price_raw,
            'category': category_id,
            'variants': variants_raw,
        }
        errors = {}

        if not title:
            errors['title'] = "Mahsulot nomi majburiy."

        if not category_id:
            errors['category'] = "Kategoriya tanlash majburiy."
            category = None
        else:
            category = Category.objects.filter(id=category_id).first()
            if not category:
                errors['category'] = "Tanlangan kategoriya topilmadi."

        try:
            price = Decimal(price_raw)
            if price <= 0:
                errors['price'] = "Narx 0 dan katta bo'lishi kerak."
        except (InvalidOperation, TypeError):
            price = None
            errors['price'] = "Narxni to'g'ri kiriting."

        disc_price = None
        if disc_price_raw:
            try:
                disc_price = Decimal(disc_price_raw)
                if disc_price <= 0:
                    errors['disc_price'] = "Chegirma narxi 0 dan katta bo'lishi kerak."
                elif price is not None and disc_price >= price:
                    errors['disc_price'] = "Chegirma narxi asosiy narxdan kichik bo'lishi kerak."
            except (InvalidOperation, TypeError):
                errors['disc_price'] = "Chegirma narxini to'g'ri kiriting."

        if not image:
            errors['image'] = "Asosiy rasm majburiy."

        variant_errors = []
        parsed_variants = []
        if variants_raw:
            lines = [line.strip() for line in variants_raw.splitlines() if line.strip()]
            for i, line in enumerate(lines, start=1):
                parts = [p.strip() for p in line.split(',')]
                if len(parts) != 3:
                    variant_errors.append(f"{i}-qator formati noto'g'ri. Namuna: M,Qora,10")
                    continue
                v_size, v_colour, v_qty_raw = parts
                if not v_size or not v_colour:
                    variant_errors.append(f"{i}-qatorda size va color bo'sh bo'lmasligi kerak.")
                    continue
                try:
                    v_qty = int(v_qty_raw)
                except ValueError:
                    variant_errors.append(f"{i}-qatorda qty son bo'lishi kerak.")
                    continue
                if v_qty < 0:
                    variant_errors.append(f"{i}-qatorda qty manfiy bo'lmasligi kerak.")
                    continue
                parsed_variants.append({'size': v_size, 'colour': v_colour, 'quantity': v_qty})

        if variant_errors:
            errors['variants'] = " | ".join(variant_errors)

        if errors:
            request.session['add_product_errors'] = errors
            request.session['add_product_form'] = form_data
            return redirect(next_url)

        product = Product.objects.create(
            title=title,
            desc=desc,
            price=price_raw,
            disc_price=disc_price if disc_price_raw else None,
            quantity=0,
            category=category,
            image=image
        )

        total_qty = 0
        for v in parsed_variants:
            ProductVariant.objects.create(
                product=product,
                size=v["size"],
                colour=v["colour"],
                quantity=v["quantity"]
            )
            total_qty += v["quantity"]
        product.quantity = total_qty
        product.save()

        for img in images:
            ProductImage.objects.create(
                product=product,
                image=img
            )

        request.session.pop('add_product_errors', None)
        request.session.pop('add_product_form', None)
        messages.success(request, "Mahsulot muvaffaqiyatli qo'shildi.")
        return redirect(next_url)

class UpdateProductView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def get(self,request,id):
        product=Product.objects.get(id=id)
        categories=Category.objects.all()
        images=ProductImage.objects.filter(product=product)
        context={
            'product':product,
            'categories':categories,
            'images':images
        }
        return render(request,'dashboard/dashboard.html',context)

    def post(self,request,id):
        product=Product.objects.get(id=id)

        product.title = request.POST.get('title')
        product.desc = request.POST.get('desc')
        product.price = request.POST.get('price')
        product.disc_price = request.POST.get('disc_price')
        product.category_id = request.POST.get('category')

        if request.FILES.get('image'):
            product.image=request.FILES.get('image')
        product.save()

        variants_raw = request.POST.get('variants', '')
        ProductVariant.objects.filter(product=product).delete()
        total_qty = 0
        variants = _parse_variants(variants_raw)
        for v in variants:
            ProductVariant.objects.create(
                product=product,
                size=v["size"],
                colour=v["colour"],
                quantity=v["quantity"]
            )
            total_qty += v["quantity"]
        product.quantity = total_qty
        product.save()

        images = request.FILES.getlist('images')
        for img in images:
            ProductImage.objects.create(product=product,image=img)

        return redirect('dashboard:admin-pannel')

class DeleteProductView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def post(self, request, id):
        product = Product.objects.get(id=id)
        product.delete()
        return redirect('dashboard:admin-products')


class AddCategoryView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def post(self, request):
        name = request.POST.get('name')
        image = request.FILES.get('image')

        if not name:
            return redirect('dashboard:admin-pannel')

        Category.objects.create(
            name=name,
            image=image
        )

        return redirect(_get_next_url(request, 'dashboard:admin-products'))


class AddCardView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def post(self, request):
        number = (request.POST.get('number') or '').strip()
        name = (request.POST.get('name') or '').strip()
        card_type = (request.POST.get('type') or '').strip()

        if not number or not name or not card_type:
            return redirect(_get_next_url(request, 'dashboard:admin-pannel'))

        Card.objects.create(
            user=request.user,
            number=number,
            name=name,
            type=card_type
        )
        return redirect(_get_next_url(request, 'dashboard:admin-pannel'))


class UpdateCardView(LoginRequiredMixin, UserPassesTestMixin, View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def post(self, request, id):
        card = get_object_or_404(Card, id=id)
        number = (request.POST.get('number') or '').strip()
        name = (request.POST.get('name') or '').strip()
        card_type = (request.POST.get('type') or '').strip()

        if number:
            card.number = number
        if name:
            card.name = name
        if card_type:
            card.type = card_type
        card.save()
        return redirect(_get_next_url(request, 'dashboard:admin-pannel'))
