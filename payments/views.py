from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin

from payments.models import Payment
from users.models import Cart, CartItem, Order, OrderItem, Card
from products.models import ProductVariant
from django.db import transaction
from django.db.models import Sum
from django.contrib import messages


# Create your views here.


class CartView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_items = cart.items.select_related('product')
        subtotal = sum(
            (item.product.disc_price or item.product.price) * item.quantity
            for item in cart_items
        )
        total = subtotal
        return render(request, 'payments/cart.html', {
            'cart_items': cart_items,
            'subtotal': subtotal,
            'total': total,
        })

    def post(self, request):
        action = request.POST.get('action')
        item_id = request.POST.get('item_id')
        if not item_id:
            return redirect('payments:cart')

        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        if action == 'remove':
            cart_item.delete()
        elif action == 'update':
            try:
                qty = int(request.POST.get('quantity', cart_item.quantity))
            except ValueError:
                qty = cart_item.quantity
            qty = max(1, qty)
            if cart_item.size or cart_item.colour:
                variant = ProductVariant.objects.filter(
                    product=cart_item.product,
                    size=cart_item.size or "",
                    colour=cart_item.colour or "",
                ).first()
                if not variant or qty > variant.quantity:
                    messages.error(request, "Tanlangan variantda yetarli mahsulot yo'q.")
                    return redirect('payments:cart')
            else:
                if qty > cart_item.product.quantity:
                    messages.error(request, "Mavjud mahsulot sonidan ko'p tanlab bo'lmaydi.")
                    return redirect('payments:cart')
            cart_item.quantity = qty
            cart_item.save()
        return redirect('payments:cart')


class CheckoutView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_items = cart.items.select_related('product')
        subtotal = sum(
            (item.product.disc_price or item.product.price) * item.quantity
            for item in cart_items
        )
        total = subtotal
        return render(request, 'payments/checkout.html', {
            'cart_items': cart_items,
            'subtotal': subtotal,
            'total': total,
        })

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart_items = cart.items.select_related('product')
        if not cart_items.exists():
            return redirect('payments:cart')

        address = request.POST.get('address', '').strip()
        phone = request.POST.get('phone', '').strip()
        payment_method = 'card'
        if not address or not phone:
            messages.error(request, "Manzil va telefon majburiy.")
            return redirect('payments:checkout')

        try:
            with transaction.atomic():
                order = Order.objects.create(
                user=request.user,
                cart=cart,
                address=address,
                phone=phone,
                payment_method=payment_method,
                )

                for item in cart_items:
                    if item.size or item.colour:
                        variant = ProductVariant.objects.filter(
                            product=item.product,
                            size=item.size or "",
                            colour=item.colour or "",
                        ).select_for_update().first()
                        if not variant or variant.quantity < item.quantity:
                            messages.error(request, "Tanlangan variantda yetarli mahsulot yo'q.")
                            raise ValueError("Insufficient stock")

                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        quantity=item.quantity,
                        size=item.size,
                        colour=item.colour,
                    )

                order.save()
                cart_items.delete()

            return redirect('payments:payment_by_order', order_id=order.id)
        except ValueError:
            return redirect('payments:cart')


class OrdersView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        orders = Order.objects.filter(user=request.user).order_by('-id')
        return render(request, 'payments/orders.html', {'orders': orders})


class OrderSuccessView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        order = Order.objects.filter(user=request.user).order_by('-id').first()
        if not order:
            messages.info(request, "Sizda hali buyurtma yo'q.")
            return redirect('payments:orders')
        return render(request, 'payments/order_success.html', {'order': order})

    def post(self, request):
        order = Order.objects.filter(user=request.user).order_by('-id').first()
        if not order:
            messages.info(request, "Sizda hali buyurtma yo'q.")
            return redirect('payments:orders')
        return render(request, 'payments/order_success.html', {'order': order})


class OrderSuccesView(View):
    def get(self, request):
        return render(request, 'payments/order_succes.html')

class AdminApprovePaymentsView(LoginRequiredMixin,View):
    login_url = 'users:login'

    def test_func(self):
        return self.request.user.is_staff

    def post(self,request,payment_id):
        payment = get_object_or_404(Payment,id=payment_id)

        if payment.status == 'approved':
            messages.info(request,"Bu to'lov allaqachon tasdiqlangan.")
            return redirect('payments:admin-payments')

        with transaction.atomic():
            order = payment.order
            if order.status == 'pending':
                for item in order.order_items.select_related('product').all():
                    product = item.product
                    if item.size or item.colour:
                        variant = ProductVariant.objects.select_for_update().filter(
                            product=product,
                            size=item.size or "",
                            colour=item.colour or "",
                        ).first()
                        if not variant or variant.quantity < item.quantity:
                            messages.error(
                                request,
                                f"{product.title} ({item.size or '-'} / {item.colour or '-'}) uchun yetarli mahsulot yo'q."
                            )
                            return redirect('payments:admin-payments')
                        variant.quantity -= item.quantity
                        variant.save(update_fields=['quantity'])
                        total_qty = ProductVariant.objects.filter(product=product).aggregate(
                            total=Sum('quantity')
                        )['total'] or 0
                        product.quantity = total_qty
                        product.save(update_fields=['quantity'])
                    else:
                        if product.quantity < item.quantity:
                            messages.error(
                                request, f"{product.title} uchun yetarli mahsulot yo'q"
                            )
                            return redirect('payments:admin-payments')
                        product.quantity -= item.quantity
                        product.save(update_fields=['quantity'])

            payment.status = 'approved'
            payment.save(update_fields=['status'])

            order.status = 'processing'
            order.save(update_fields=['status'])

        messages.success(request,"To'lov tasdiqlandi va stock yangilandi")
        return redirect ("payments:admin-payments")


class UserPaymentView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def _resolve_order(self, request, order_id=None):
        if order_id is not None:
            return get_object_or_404(Order, id=order_id, user=request.user)
        return Order.objects.filter(user=request.user).order_by('-id').first()

    def get(self, request, order_id=None):
        order = self._resolve_order(request, order_id=order_id)

        if not order:
            messages.info(request, "To'lov uchun buyurtma topilmadi.")
            return redirect('payments:orders')

        if order and hasattr(order, 'payment'):
            messages.info(request,"Bu buyurtma uchun to'lov yuborilgan")
            return redirect('payments:orders')

        card = Card.objects.filter(user__is_staff=True).order_by('-id').first()

        return render(request,'payments/user_payment.html',{'order':order,'card':card})

    def post(self,request,order_id=None):
        order = self._resolve_order(request, order_id=order_id)
        if not order:
            messages.error(request, "Tasdiqlash uchun buyurtma topilmadi.")
            return redirect('payments:orders')

        if hasattr(order, 'payment'):
            messages.info(request, "Bu buyurtma uchun to'lov allaqachon yuborilgan.")
            return redirect('payments:orders')

        receipt = request.FILES.get('receipt')

        if not receipt:
            messages.error(request,'Checkni  yuklash majburiy!')
            return redirect('payments:payment_by_order', order_id=order.id)

        Payment.objects.create(
            user=request.user,
            order=order,
            receipt=receipt
        )
        messages.success(
            request, "Yo'lov yuborildi. Admin tekshiruvini kuting."
        )
        return redirect ('payments:order_success')


class PaymentCreateView(View):
    def post(self, request):
        return redirect('payments:order_success')
