from django.db import models
from django.urls import reverse
from django.conf import settings
from django.utils.text import slugify
from django.core.files.base import ContentFile
import os
import re
import pymupdf
import requests
from cloudinary.models import CloudinaryField

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    cat_image = CloudinaryField(resource_type='image', folder='cat_images/', blank=True)
    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['name']
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    def get_url(self):
        return reverse('category_materials', args=[self.slug])
    def __str__(self):
        return self.name

class Material(models.Model):
    title = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='materials')
    file = CloudinaryField(resource_type='raw', folder='materials/', blank=True)
    thumbnail = CloudinaryField(resource_type='image', folder='thumbnails/', blank=True, null=True)
    page_count = models.IntegerField(default=0)
    file_size = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']
    def save(self, *args, **kwargs):
        if not self.title and self.file:
            filename = os.path.basename(str(self.file.name))
            name = os.path.splitext(filename)[0]
            self.title = re.sub(r'[-_]+', ' ', name).strip().title()[:200] or "Untitled Material"
        if not self.slug:
            base = slugify(self.title)[:90] or "material"
            slug = base
            counter = 1
            while Material.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        if self.file and (not self.thumbnail or not self.page_count or not self.file_size):
            try:
                response = requests.get(self.file.url, timeout=30)
                response.raise_for_status()
                pdf_bytes = response.content
                size = len(pdf_bytes)
                self.file_size = f"{size / 1024:.0f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.1f} MB"
                if not pdf_bytes.startswith(b'%PDF'):
                    print(f"Not a PDF, skipping thumbnail: {self.title}")
                    super().save(update_fields=['file_size'])
                    return
                doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
                self.page_count = len(doc)
                if not self.thumbnail and len(doc) > 0:
                    pix = doc.load_page(0).get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
                    self.thumbnail.save(f"{self.slug}_thumb.png", ContentFile(pix.tobytes("png")), save=False)
                doc.close()
                super().save(update_fields=['thumbnail', 'page_count', 'file_size'])
            except Exception as e:
                print(f"Thumbnail error for {self.title}: {e}")
    def get_url(self):
        return reverse('material_detail', args=[self.category.slug, self.slug])
    def download_url(self):
        if not self.file:
            return ""
        url = self.file.url
        return url.replace("/upload/", "/upload/fl_attachment/", 1) if "/upload/" in url else url
    def __str__(self):
        return self.title

class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarks')
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='bookmarked_by')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ('user', 'material')
    def __str__(self):
        return f"{self.user.username} - {self.material.title}"

class Sponsor(models.Model):
    name = models.CharField(max_length=100)
    logo = CloudinaryField(resource_type='image', folder='sponsors/', blank=True, null=True)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.name

class Campaign(models.Model):
    STATUS_CHOICES = [('pending','Pending - Waiting for Owner'),('active','Active - Students Can See'),('paused','Paused by Owner'),('rejected','Rejected by Owner')]
    sponsor = models.ForeignKey(Sponsor, on_delete=models.CASCADE, related_name='campaigns')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = CloudinaryField(resource_type='image', folder='campaigns/', blank=True, null=True)
    link = models.URLField(blank=True)
    target = models.CharField(max_length=100, default="All students")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']
    def __str__(self):
        return f"{self.sponsor.name} - {self.title} - {self.status}"

class Group(models.Model):
    name = models.CharField(max_length=100)
    subject = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    photo = CloudinaryField(resource_type='image', folder='group_photos/', blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_groups')
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, through='GroupMember', related_name='discussion_groups')
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.name

class GroupMember(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    is_admin = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ('group', 'user')

class GroupMessage(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    text = models.TextField(blank=True, default='')
    attachment = CloudinaryField(resource_type='auto', folder='chat_files/', blank=True, null=True)
    audio = CloudinaryField(resource_type='video', folder='chat_voice/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['created_at']

class PrivateMessage(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_messages')
    text = models.TextField(blank=True, default='')
    attachment = CloudinaryField(resource_type='auto', folder='chat_files/', blank=True, null=True)
    audio = CloudinaryField(resource_type='video', folder='chat_voice/', blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['created_at']

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    photo = CloudinaryField(resource_type='image', folder='profiles/', blank=True, null=True)
    bio = models.TextField(max_length=200, blank=True)
    school = models.CharField(max_length=100, blank=True)
    class_level = models.CharField(max_length=20, blank=True)
    district = models.CharField(max_length=50, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self):
        return f"Profile - {self.user.username}"