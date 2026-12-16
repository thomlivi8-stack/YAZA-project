from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.http import HttpResponse
import pymupdf
from .models import Category, Material, Bookmark, Sponsor, Campaign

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

    # NEW: Students see ONLY active campaigns - pending/paused/rejected are hidden
    active_campaigns = Campaign.objects.filter(status='active').select_related('sponsor')
    active_campaigns = Campaign.objects.filter(status='active').select_related('sponsor')[:2]
    return render(request, 'home.html', {
        'categories': categories,
        'latest_materials': materials_qs[:12],
        'total_count': Material.objects.count(),
        'result_count': materials_qs.count(),
        'q': q,
        'campaigns': active_campaigns,  # NEW - use in home.html
    })

# ==========================================
# CATEGORY MATERIALS
# ==========================================
@login_required(login_url='/accounts/login/')
def category_materials(request, slug):
    category = get_object_or_404(Category, slug=slug)
    materials = Material.objects.filter(category=category).order_by('-created_at')
    return render(request, 'category.html', {
        'category': category,
        'materials': materials,
    })

# ==========================================
# MATERIAL DETAIL
# ==========================================
@login_required(login_url='/accounts/login/')
def material_detail(request, cat_slug, slug):
    material = get_object_or_404(Material, slug=slug, category__slug=cat_slug)
    is_bookmarked = False
    if request.user.is_authenticated:
        is_bookmarked = Bookmark.objects.filter(user=request.user, material=material).exists()
    return render(request, 'material_detail.html', {
        'material': material,
        'is_bookmarked': is_bookmarked,
    })

# ==========================================
# BOOKMARKS
# ==========================================
@login_required(login_url='/accounts/login/')
def bookmarks(request):
    saved = Bookmark.objects.filter(user=request.user).select_related('material', 'material__category').order_by('-created_at')
    return render(request, 'bookmark.html', {
        'bookmarks': saved,
    })

# ==========================================
# TOGGLE BOOKMARK
# ==========================================
@login_required(login_url='/accounts/login/')
@require_POST
def toggle_bookmark(request, material_id):
    material = get_object_or_404(Material, id=material_id)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, material=material)
    if not created:
        bookmark.delete()
    return redirect(material.get_url())

# ==========================================
# SEARCH - reuses home
# ==========================================
def search(request):
    return home(request)

# =========================================================
# NEW - OWNER SPONSOR DASHBOARD
# Same database as Django Admin - Both will stay in sync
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
        'pending': pending,
        'active': active,
        'paused': paused,
        'rejected': rejected,
        'sponsors': sponsors,
        'pending_count': pending.count(),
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

# ==========================================
# ONE-TIME FIX - PAGE COUNT FOR OLD MATERIALS
# DELETE AFTER USE - Render free has no shell
# ==========================================
@login_required(login_url='/accounts/login/')
def fix_page_counts(request):
    if not request.user.is_superuser:
        return HttpResponse("Not allowed")
    
    fixed = 0
    for m in Material.objects.all():
        if m.file and m.page_count == 0:
            try:
                m.file.open()
                data = m.file.read()
                m.file.close()
                doc = pymupdf.open(stream=data, filetype="pdf")
                m.page_count = len(doc)
                doc.close()
                m.save(update_fields=['page_count'])
                fixed += 1
            except Exception as e:
                print(f"FAILED {m.title}: {e}")
    
    return HttpResponse(f"Done! Fixed {fixed} materials. Now delete this view.")