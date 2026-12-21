from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.contrib.auth import get_user_model
from django.db.models import Count
from .models import Category, Material, Bookmark, Sponsor, Campaign, Group, GroupMember, GroupMessage, PrivateMessage, Profile
User = get_user_model()

# ==========================================
# HOMEPAGE
# ==========================================
def home(request):
    q = request.GET.get('q', '').strip()[:100]
    categories = Category.objects.all().order_by('name')
    materials_qs = Material.objects.select_related('category').order_by('-created_at')
    if q:
        materials_qs = materials_qs.filter(
            Q(title__icontains=q) |
            Q(category__name__icontains=q) |
            Q(slug__icontains=q)
        ).distinct()
    active_campaigns = Campaign.objects.filter(status='active').select_related('sponsor')[:2]
    return render(request, 'home.html', {
        'categories': categories,
        'latest_materials': materials_qs[:12],
        'total_count': Material.objects.count(),
        'result_count': materials_qs.count(),
        'q': q,
        'campaigns': active_campaigns,
    })

# ==========================================
# CATEGORY MATERIALS
# ==========================================
@login_required(login_url='/accounts/login/')
def category_materials(request, slug):
    category = get_object_or_404(Category, slug=slug)
    materials = Material.objects.filter(category=category).order_by('-created_at')
    return render(request, 'category.html', {'category': category, 'materials': materials})

# ==========================================
# MATERIAL DETAIL
# ==========================================
@login_required(login_url='/accounts/login/')
def material_detail(request, cat_slug, slug):
    material = get_object_or_404(Material, slug=slug, category__slug=cat_slug)
    is_bookmarked = False
    if request.user.is_authenticated:
        is_bookmarked = Bookmark.objects.filter(user=request.user, material=material).exists()
    return render(request, 'material_detail.html', {'material': material, 'is_bookmarked': is_bookmarked})

# ==========================================
# BOOKMARKS
# ==========================================
@login_required(login_url='/accounts/login/')
def bookmarks(request):
    saved = Bookmark.objects.filter(user=request.user).select_related('material', 'material__category').order_by('-created_at')
    return render(request, 'bookmark.html', {'bookmarks': saved})

@login_required(login_url='/accounts/login/')
@require_POST
def toggle_bookmark(request, material_id):
    material = get_object_or_404(Material, id=material_id)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, material=material)
    if not created:
        bookmark.delete()
    return redirect(material.get_url())

def search(request):
    return home(request)

# =========================================================
# OWNER SPONSOR DASHBOARD
# =========================================================
def is_owner(user):
    return user.is_authenticated and user.is_superadmin

@login_required(login_url='/accounts/login/')
@user_passes_test(is_owner, login_url='/accounts/login/')
def owner_sponsors(request):
    pending = Campaign.objects.filter(status='pending').select_related('sponsor')
    active = Campaign.objects.filter(status='active').select_related('sponsor')
    paused = Campaign.objects.filter(status='paused').select_related('sponsor')
    rejected = Campaign.objects.filter(status='rejected').select_related('sponsor')
    sponsors = Sponsor.objects.all()
    return render(request, 'owner_sponsors.html', {
        'pending': pending, 'active': active, 'paused': paused,
        'rejected': rejected, 'sponsors': sponsors, 'pending_count': pending.count(),
    })

@login_required(login_url='/accounts/login/')
@user_passes_test(is_owner, login_url='/accounts/login/')
@require_POST
def owner_campaign_action(request, pk):
    campaign = get_object_or_404(Campaign, pk=pk)
    action = request.POST.get('action')
    if action == 'approve':
        campaign.status = 'active'
    elif action == 'reject':
        campaign.status = 'rejected'
    elif action == 'pause':
        campaign.status = 'paused'
    elif action == 'resume':
        campaign.status = 'active'
    campaign.save()
    return redirect('owner_sponsors')

# =========================================================
# DISCUSSION GROUPS
# =========================================================
@login_required(login_url='/accounts/login/')
def discussion_list(request):
    groups = Group.objects.filter(members=request.user).annotate(member_count=Count('members', distinct=True)).order_by('-created_at')
    return render(request, 'discussion_list.html', {'groups': groups})

@login_required(login_url='/accounts/login/')
def group_create(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if name:
            group = Group.objects.create(
                name=name[:100],
                subject=request.POST.get('subject', '').strip()[:50],
                description=request.POST.get('description', '').strip(),
                photo=request.FILES.get('photo'),
                created_by=request.user,
            )
            GroupMember.objects.create(group=group, user=request.user, is_admin=True)
            return redirect('group_add_members', group_id=group.id)
    return render(request, 'group_create.html')

@login_required(login_url='/accounts/login/')
def group_chat(request, group_id):
    group = get_object_or_404(Group, id=group_id, members=request.user)
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        attachment = request.FILES.get('attachment')
        audio = request.FILES.get('audio')
        if attachment and attachment.size > 10 * 1024 * 1024:
            attachment = None
        if audio and audio.size > 5 * 1024 * 1024:
            audio = None
        if text or attachment or audio:
            GroupMessage.objects.create(group=group, sender=request.user, text=text, attachment=attachment, audio=audio)
        return redirect('group_chat', group_id=group.id)
    messages = group.messages.select_related('sender', 'sender__profile')
    members = group.memberships.select_related('user', 'user__profile')
    is_admin = members.filter(user=request.user, is_admin=True).exists()
    return render(request, 'group_chat.html', {'group': group, 'messages': messages, 'members': members, 'is_admin': is_admin})

@login_required(login_url='/accounts/login/')
def group_profile(request, group_id):
    group = get_object_or_404(Group, id=group_id, members=request.user)
    members = group.memberships.select_related('user', 'user__profile').order_by('joined_at')
    is_admin = members.filter(user=request.user, is_admin=True).exists()
    return render(request, 'group_profile.html', {
        'group': group,
        'members': members,
        'is_admin': is_admin,
        'member_count': members.count(),
    })

@login_required(login_url='/accounts/login/')
def group_edit(request, group_id):
    group = get_object_or_404(Group, id=group_id, members=request.user)
    is_admin = group.memberships.filter(user=request.user, is_admin=True).exists()
    if group.created_by != request.user and not is_admin:
        return redirect('group_profile', group_id=group.id)
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if name:
            group.name = name[:100]
        group.subject = request.POST.get('subject', '').strip()[:50]
        group.description = request.POST.get('description', '').strip()
        if request.FILES.get('photo'):
            group.photo = request.FILES['photo']
        group.save()
        return redirect('group_profile', group_id=group.id)
    return render(request, 'group_edit.html', {'group': group})

@login_required(login_url='/accounts/login/')
@require_POST
def group_leave(request, group_id):
    group = get_object_or_404(Group, id=group_id, members=request.user)
    if group.created_by == request.user:
        return redirect('group_profile', group_id=group.id)
    GroupMember.objects.filter(group=group, user=request.user).delete()
    return redirect('discussion')

@login_required(login_url='/accounts/login/')
def group_add_members(request, group_id):
    group = get_object_or_404(Group, id=group_id, members=request.user)
    if not group.memberships.filter(user=request.user, is_admin=True).exists():
        return redirect('group_chat', group_id=group.id)
    if request.method == 'POST':
        for uid in request.POST.getlist('user_ids'):
            user = User.objects.filter(id=uid).first()
            if user:
                GroupMember.objects.get_or_create(group=group, user=user)
        return redirect('group_chat', group_id=group.id)
    q = request.GET.get('q', '').strip()
    users = User.objects.exclude(id__in=group.members.values_list('id', flat=True))
    if q:
        users = users.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    return render(request, 'group_add_members.html', {'group': group, 'users': users[:50], 'q': q})

@login_required(login_url='/accounts/login/')
@require_POST
def group_remove_member(request, group_id, user_id):
    group = get_object_or_404(Group, id=group_id, created_by=request.user)
    if user_id != request.user.id:
        GroupMember.objects.filter(group=group, user_id=user_id).delete()
    return redirect('group_chat', group_id=group.id)

# =========================================================
# INBOX - private messages
# =========================================================
@login_required(login_url='/accounts/login/')
def inbox(request):
    msgs = PrivateMessage.objects.filter(Q(sender=request.user) | Q(receiver=request.user)).select_related('sender', 'receiver').order_by('-created_at')
    seen, conversations = set(), []
    for m in msgs:
        other = m.receiver if m.sender == request.user else m.sender
        if other.id not in seen:
            seen.add(other.id)
            unread = PrivateMessage.objects.filter(sender=other, receiver=request.user, is_read=False).count()
            conversations.append({'user': other, 'last': m, 'unread': unread})
    q = request.GET.get('q', '').strip()
    users = User.objects.exclude(id=request.user.id)
    if q:
        users = users.filter(Q(username__icontains=q) | Q(first_name__icontains=q))
    return render(request, 'inbox.html', {'conversations': conversations, 'users': users[:50] if q else [], 'q': q})

@login_required(login_url='/accounts/login/')
def private_chat(request, username):
    other = get_object_or_404(User, username=username)
    if other == request.user:
        return redirect('inbox')
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        attachment = request.FILES.get('attachment')
        audio = request.FILES.get('audio')
        if attachment and attachment.size > 10 * 1024 * 1024:
            attachment = None
        if audio and audio.size > 5 * 1024 * 1024:
            audio = None
        if text or attachment or audio:
            PrivateMessage.objects.create(sender=request.user, receiver=other, text=text, attachment=attachment, audio=audio)
        return redirect('private_chat', username=username)
    PrivateMessage.objects.filter(sender=other, receiver=request.user, is_read=False).update(is_read=True)
    messages = PrivateMessage.objects.filter(
        Q(sender=request.user, receiver=other) | Q(sender=other, receiver=request.user)
    ).select_related('sender', 'sender__profile')
    return render(request, 'private_chat.html', {'other': other, 'messages': messages})

# =========================================================
# EDIT / DELETE MESSAGES
# =========================================================
@login_required(login_url='/accounts/login/')
@require_POST
def group_message_edit(request, message_id):
    msg = get_object_or_404(GroupMessage, id=message_id, sender=request.user)
    text = request.POST.get('text', '').strip()
    if text:
        msg.text = text
        msg.save(update_fields=['text'])
    return redirect('group_chat', group_id=msg.group_id)

@login_required(login_url='/accounts/login/')
@require_POST
def group_message_delete(request, message_id):
    msg = get_object_or_404(GroupMessage, id=message_id)
    is_admin = msg.group.memberships.filter(user=request.user, is_admin=True).exists()
    if msg.sender == request.user or is_admin:
        group_id = msg.group_id
        msg.delete()
        return redirect('group_chat', group_id=group_id)
    return redirect('group_chat', group_id=msg.group_id)

@login_required(login_url='/accounts/login/')
@require_POST
def private_message_edit(request, message_id):
    msg = get_object_or_404(PrivateMessage, id=message_id, sender=request.user)
    text = request.POST.get('text', '').strip()
    if text:
        msg.text = text
        msg.save(update_fields=['text'])
    return redirect('private_chat', username=msg.receiver.username)

@login_required(login_url='/accounts/login/')
@require_POST
def private_message_delete(request, message_id):
    msg = get_object_or_404(PrivateMessage, id=message_id, sender=request.user)
    username = msg.receiver.username
    msg.delete()
    return redirect('private_chat', username=username)

# =========================================================
# PROFILE
# =========================================================
@login_required(login_url='/accounts/login/')
def profile_view(request, username):
    profile_user = get_object_or_404(User, username=username)
    profile, created = Profile.objects.get_or_create(user=profile_user)
    return render(request, 'profile.html', {'profile_user': profile_user, 'profile': profile})

@login_required(login_url='/accounts/login/')
def profile_edit(request):
    profile, created = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', '').strip()[:30]
        request.user.last_name = request.POST.get('last_name', '').strip()[:30]
        request.user.save(update_fields=['first_name', 'last_name'])
        profile.bio = request.POST.get('bio', '').strip()[:200]
        profile.school = request.POST.get('school', '').strip()[:100]
        profile.class_level = request.POST.get('class_level', '').strip()[:20]
        profile.district = request.POST.get('district', '').strip()[:50]
        if request.FILES.get('photo'):
            profile.photo = request.FILES['photo']
        profile.save()
        return redirect('profile_view', username=request.user.username)
    return render(request, 'profile_edit.html', {'profile': profile})