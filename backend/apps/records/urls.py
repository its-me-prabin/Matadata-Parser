from django.urls import path
from .views import RecordDetailView, RecordApproveView, RecordRejectView, RecordReprocessView

urlpatterns = [
    path('<uuid:id>/',            RecordDetailView.as_view(),   name='record-detail'),
    path('<uuid:id>/approve/',    RecordApproveView.as_view(),  name='record-approve'),
    path('<uuid:id>/reject/',     RecordRejectView.as_view(),   name='record-reject'),
    path('<uuid:id>/reprocess/',  RecordReprocessView.as_view(), name='record-reprocess'),
]
