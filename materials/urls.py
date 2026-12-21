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

    # DISCUSSION GROUPS
    path('discussion/', views.discussion_list, name='discussion'),
    path('discussion/create/', views.group_create, name='group_create'),
    path('discussion/<int:group_id>/', views.group_chat, name='group_chat'),
    path('discussion/<int:group_id>/profile/', views.group_profile, name='group_profile'),
    path('discussion/<int:group_id>/edit/', views.group_edit, name='group_edit'),
    path('discussion/<int:group_id>/leave/', views.group_leave, name='group_leave'),
    path('discussion/<int:group_id>/add/', views.group_add_members, name='group_add_members'),
    path('discussion/<int:group_id>/remove/<int:user_id>/', views.group_remove_member, name='group_remove_member'),
    path('discussion/message/<int:message_id>/edit/', views.group_message_edit, name='group_message_edit'),
    path('discussion/message/<int:message_id>/delete/', views.group_message_delete, name='group_message_delete'),

    # INBOX - private messages
    path('inbox/', views.inbox, name='inbox'),
    path('inbox/<str:username>/', views.private_chat, name='private_chat'),
    path('inbox/message/<int:message_id>/edit/', views.private_message_edit, name='private_message_edit'),
    path('inbox/message/<int:message_id>/delete/', views.private_message_delete, name='private_message_delete'),

    # PROFILE
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('profile/<str:username>/', views.profile_view, name='profile_view'),

    # OWNER SPONSOR DASHBOARD
    path('owner/sponsors/', views.owner_sponsors, name='owner_sponsors'),
    path('owner/campaign/<int:pk>/action/', views.owner_campaign_action, name='owner_campaign_action'),
]