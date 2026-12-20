from django.contrib import admin

from .models import Comment, Favorite, Tip, TipVote

admin.site.register([Comment, Favorite, Tip, TipVote])
