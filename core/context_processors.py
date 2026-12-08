"""Global template context for store settings and navigation categories."""

from django.db.utils import OperationalError, ProgrammingError
from core.models import StoreSettings
from products.models import Category


def store_context(request):
    """Inject active store settings and top-level categories into all templates."""
    settings_obj = StoreSettings.get_settings()
    try:
        nav_categories = list(Category.objects.filter(is_active=True)[:8])
    except (OperationalError, ProgrammingError):
        nav_categories = []

    return {
        'store_settings': settings_obj,
        'nav_categories': nav_categories,
    }
