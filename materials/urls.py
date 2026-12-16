from django.urls import path
from . import views
from .views import owner_sponsors

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search, name='search'),
    path('category/<slug:slug>/', views.category_materials, name='category_materials'),
    path('category/<slug:cat_slug>/<slug:slug>/', views.material_detail, name='material_detail'),
    path('bookmarks/', views.bookmarks, name='bookmarks'),
    path('bookmark/toggle/<int:material_id>/', views.toggle_bookmark, name='toggle_bookmark'),
    path('fix-page-counts-12345/', views.fix_page_counts, name='fix_page_counts'),

    # NEW - OWNER SPONSOR DASHBOARD - Only superuser can open
    path('owner/sponsors/', views.owner_sponsors, name='owner_sponsors'),
    path('owner/campaign/<int:pk>/action/', views.owner_campaign_action, name='owner_campaign_action'),
]