from django.contrib import admin

from technologies.models import Technology, TechnologyAlias

admin.site.register(Technology)
admin.site.register(TechnologyAlias)
