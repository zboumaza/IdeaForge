"""
Register Idea models in Django Admin panel.

This lets you manage Ideas, Tags, and Endorsements through
Django's admin interface at http://localhost:8000/admin/
"""

from django.contrib import admin

from .models import Endorsement, Idea, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Admin panel configuration for Tags."""
    list_display = ('name',)
    search_fields = ('name',)


class EndorsementInline(admin.TabularInline):
    """
    Show endorsements inline on the Idea detail page.
    This means when you view an idea in admin, you'll see
    all its endorsements listed below it.
    """
    model = Endorsement
    extra = 0  # Don't show empty forms
    readonly_fields = ('user', 'created_at')


@admin.register(Idea)
class IdeaAdmin(admin.ModelAdmin):
    """Admin panel configuration for Ideas."""
    list_display = ('title', 'author', 'status', 'visibility', 'endorsement_count', 'created_at')
    list_filter = ('status', 'visibility', 'created_at')
    search_fields = ('title', 'description', 'author__username')
    readonly_fields = ('created_at', 'updated_at', 'endorsement_count')
    filter_horizontal = ('tags',)
    inlines = [EndorsementInline]

    def endorsement_count(self, obj):
        return obj.endorsements.count()
    endorsement_count.short_description = 'Endorsements'


@admin.register(Endorsement)
class EndorsementAdmin(admin.ModelAdmin):
    """Admin panel configuration for Endorsements."""
    list_display = ('idea', 'user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('idea__title', 'user__username')
