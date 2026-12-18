from .models import Material, PrivateMessage

def menu_links(request):
    links = Material.objects.all()
    return dict(links=links)

def unread_count(request):
    if request.user.is_authenticated:
        return {'unread_count': PrivateMessage.objects.filter(receiver=request.user, is_read=False).count()}
    return {'unread_count': 0}