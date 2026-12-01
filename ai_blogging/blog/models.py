from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blog_posts',
    )
    youtube_title = models.CharField(max_length=300)
    youtube_link = models.URLField(max_length=500)
    generated_content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.youtube_title
