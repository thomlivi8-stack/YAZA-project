from django.contrib import admin
from .models import Category, Material, Bookmark, Sponsor, Campaign

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ['title', 'slug', 'category', 'page_count', 'file_size', 'created_at']
    readonly_fields = ['thumbnail', 'page_count', 'file_size', 'slug']
    list_filter = ['category']
    #prepopulated_fields = {'slug': ('title',)}

@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ['user', 'material', 'created_at']
    list_filter = ['created_at']

# ================= NEW - SPONSOR SYSTEM =================
# This uses same database as Owner Dashboard, so both stay in sync

@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'amount_paid', 'created_at']
    search_fields = ['name', 'phone']
    list_filter = ['created_at']

@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ['title', 'sponsor', 'price', 'status', 'target', 'created_at']
    list_filter = ['status', 'sponsor']
    search_fields = ['title', 'sponsor__name']
    # Quick approve from list view - you can change status here too
    list_editable = ['status']