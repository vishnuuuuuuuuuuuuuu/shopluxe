"""Template context processor providing live navbar cart count and total."""

from decimal import Decimal
from django.db.utils import OperationalError, ProgrammingError
from cart.utils import get_existing_cart


def cart_context(request):
    """Expose cart_count and cart_total to every customer template."""
    try:
        cart = get_existing_cart(request)
        if cart:
            return {
                'cart_count': cart.total_items,
                'cart_total': cart.subtotal,
            }
    except (OperationalError, ProgrammingError):
        pass

    return {
        'cart_count': 0,
        'cart_total': Decimal('0.00'),
    }
