from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .models import (
    Observation,
    Collection
)
from .serializers import (
    RegistrationSerializer,
    ObservationCreateSerializer,
    ObservationReadSerializer,
    ObservationUpdateSerializer,
    CollectionCreateSerializer,
    CollectionAddSerializer,
)
from .utils import call_graphql_converter


class RegistrationView(APIView):
    permission_classes = []

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class ObservationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ObservationCreateSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "Observation created successfully."},
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DataRecordView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        observations = (
            Observation.objects
            .select_related("record_owner")
            .prefetch_related("observatory")
            .all()
            .order_by("id")
        )

        if not observations.exists():
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = ObservationReadSerializer(observations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ObservationCreateSerializer(
            data=request.data,
            context={"request": request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        observation_id = request.query_params.get("id")
        if not observation_id:
            return Response(
                {"detail": "id query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            observation = Observation.objects.get(id=observation_id)
        except Observation.DoesNotExist:
            return Response(
                {"detail": "Observation not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if observation.record_owner != request.user:
            return Response(
                {"detail": "You are not the owner of this observation."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ObservationUpdateSerializer(
            observation,
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            updated = serializer.save()
            response_serializer = ObservationReadSerializer(updated)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CollectionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        collection_ids = list(
            Collection.objects.filter(owner=request.user)
            .order_by("id")
            .values_list("id", flat=True)
        )
        return Response(collection_ids, status=status.HTTP_200_OK)


class CollectionCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        input_data = request.data
        if isinstance(input_data, list):
            input_data = {"message_ids": input_data}

        serializer = CollectionCreateSerializer(
            data=input_data,
            context={"request": request}
        )

        if serializer.is_valid():
            collection = serializer.save()
            return Response(
                {"created_collection_id": collection.id},
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CollectionAddView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CollectionAddSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response(status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CollectionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        try:
            collection = Collection.objects.get(id=id, owner=request.user)
        except Collection.DoesNotExist:
            return Response(
                {"detail": "Collection not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        observations = (
            collection.observations
            .select_related("record_owner")
            .prefetch_related("observatory")
            .all()
            .order_by("id")
        )

        serializer = ObservationReadSerializer(observations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)




