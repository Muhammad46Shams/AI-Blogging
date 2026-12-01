from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('youtube_title', 'user', 'created_at')
    list_filter = ('created_at', 'user')
    search_fields = ('youtube_title', 'youtube_link', 'generated_content')
