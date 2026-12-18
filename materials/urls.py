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

    # DISCUSSION GROUPS - everyone can create + add whoever they want
    path('discussion/', views.discussion_list, name='discussion'),
    path('discussion/create/', views.group_create, name='group_create'),
    path('discussion/<int:group_id>/', views.group_chat, name='group_chat'),
    path('discussion/<int:group_id>/add/', views.group_add_members, name='group_add_members'),
    path('discussion/<int:group_id>/remove/<int:user_id>/', views.group_remove_member, name='group_remove_member'),

    # INBOX - private messages
    path('inbox/', views.inbox, name='inbox'),
    path('inbox/<str:username>/', views.private_chat, name='private_chat'),

    # NEW - OWNER SPONSOR DASHBOARD - Only superuser can open
    path('owner/sponsors/', views.owner_sponsors, name='owner_sponsors'),
    path('owner/campaign/<int:pk>/action/', views.owner_campaign_action, name='owner_campaign_action'),
]