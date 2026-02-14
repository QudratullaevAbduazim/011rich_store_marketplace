from django.urls import path
from .views import AddCommentView, DeleteCommentView

app_name = 'comments'

urlpatterns = [
    path('product/<int:product_id>/comment/add/', AddCommentView.as_view(), name='add-comment'),
    path('comment/<int:comment_id>/delete/', DeleteCommentView.as_view(), name='delete-comment'),
]
