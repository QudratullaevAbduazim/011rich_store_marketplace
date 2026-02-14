# comments/views.py
from django.views import View
from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from .models import Comment  # yoki .models import Comment
from products.models import Product


class AddCommentView(LoginRequiredMixin, View):
    login_url = 'users:login'
    
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        text = (request.POST.get('text') or '').strip()
        stars_raw = request.POST.get('stars', '').strip()
        
        if not text:
            messages.error(request, "Fikr bo'sh bo'lishi mumkin emas")
            return redirect('products:product_detail', pk=product.id)  # product_id emas, pk!

        try:
            stars = int(stars_raw)
        except ValueError:
            stars = 5
        stars = max(1, min(5, stars))

        comment, created = Comment.objects.update_or_create(
            product=product,
            user=request.user,
            defaults={
                'content': text,
                'rating': stars,
            }
        )

        if created:
            messages.success(request, "Fikringiz muvaffaqiyatli qo'shildi!")
        else:
            messages.success(request, "Fikringiz yangilandi.")
        return redirect('products:product_detail', pk=product.id)  # product_id emas, pk!


class DeleteCommentView(LoginRequiredMixin, View):
    login_url = 'users:login'
    
    def post(self, request, comment_id):
        comment = get_object_or_404(Comment, id=comment_id)
        
        if comment.user != request.user and not request.user.is_staff:
            messages.error(request, "Siz bu fikrni o'chira olmaysiz")
            return redirect('products:product_detail', pk=comment.product.id)  # product_id emas, pk!
        
        product_id = comment.product.id
        comment.delete()
        messages.success(request, "Fikr o'chirildi")
        return redirect('products:product_detail', pk=product_id)  # product_id emas, pk!
