from django.contrib import admin
from .models import ActivityLog, FocusScoreLog, DistractionApp
admin.site.register(ActivityLog)
admin.site.register(FocusScoreLog)
admin.site.register(DistractionApp)
