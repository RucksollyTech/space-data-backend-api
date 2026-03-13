from django.urls import path
from .views import (
    RegistrationView,
    DataRecordView,
    CollectionListView,
    CollectionCreateView,
    CollectionAddView,
    CollectionDetailView,
    # PartialDataRecordView,
)

urlpatterns = [
    path("registration", RegistrationView.as_view(), name="registration"),
    path("datarecord", DataRecordView.as_view(), name="datarecord"),

    path("collections", CollectionListView.as_view(), name="collections"),
    # path("datarecord/partial", PartialDataRecordView.as_view(), name="datarecord-partial"),
    path("collections/create", CollectionCreateView.as_view(), name="collections-create"),
    path("collections/add", CollectionAddView.as_view(), name="collections-add"),
    path("collections/<int:id>", CollectionDetailView.as_view(), name="collections-detail"),
]