from django.contrib import admin
from accounts.models import SellerProfile, UserProfile

admin.site.register(UserProfile)
admin.site.register(SellerProfile)
