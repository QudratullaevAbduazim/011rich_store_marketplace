from users.models import Cart


def cart_count(request):
    if not request.user.is_authenticated:
        return {"cart_count": 0}
    cart, _ = Cart.objects.get_or_create(user=request.user)
    total = sum(item.quantity for item in cart.items.all())
    return {"cart_count": total}
