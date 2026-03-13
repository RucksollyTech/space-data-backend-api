from rest_framework import serializers
from .models import CustomUser, Observation, Observatory, Collection
from django.utils import timezone


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ["username", "password", "email", "nickname"]

    def create(self, validated_data):
        user = CustomUser.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
            email=validated_data["email"],
            nickname=validated_data["nickname"],
        )
        return user
    
class ObservatorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Observatory
        fields = [
            "latitude",
            "longitude",
            "observatory_name",
            "observatory_weather",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)

        if data.get("observatory_weather") is None:
            data.pop("observatory_weather", None)

        return data


class ObservationCreateSerializer(serializers.ModelSerializer):
    observatory = ObservatorySerializer(many=True, required=False)
    metadata = serializers.JSONField(write_only=True)

    class Meta:
        model = Observation
        fields = [
            "target_body_name",
            "center_body_name",
            "epoch",
            "orbital_elements",
            "state_vector",
            "observatory",
            "metadata",
        ]

    def validate(self, attrs):
        orbital_elements = attrs.get("orbital_elements")
        state_vector = attrs.get("state_vector")
        metadata = attrs.get("metadata", {})

        if not orbital_elements and not state_vector:
            raise serializers.ValidationError(
                "At least one of orbital_elements or state_vector must be provided."
            )

        if "record_payload" not in metadata or not metadata["record_payload"]:
            raise serializers.ValidationError(
                {"metadata": "record_payload is required."}
            )

        return attrs

    def create(self, validated_data):
        observatory_data = validated_data.pop("observatory", [])
        metadata = validated_data.pop("metadata")

        observation = Observation.objects.create(
            **validated_data,
            record_payload=metadata["record_payload"],
            record_owner=self.context["request"].user,
        )

        for obs in observatory_data:
            Observatory.objects.create(observation=observation, **obs)

        return observation
    
class ObservationReadSerializer(serializers.ModelSerializer):
    observatory = ObservatorySerializer(many=True, read_only=True)
    metadata = serializers.SerializerMethodField()

    class Meta:
        model = Observation
        fields = [
            "target_body_name",
            "center_body_name",
            "epoch",
            "orbital_elements",
            "state_vector",
            "observatory",
            "metadata",
        ]

    def _fmt(self, dt):
        if not dt:
            return None
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

    def get_metadata(self, obj):
        data = {
            "record_time_received": self._fmt(obj.record_time_received),
            "record_owner": obj.record_owner.nickname,
            "id": obj.id,
            "record_payload": obj.record_payload,
        }

        if obj.edited is not None:
            data["update_reason"] = obj.update_reason or "N/A"
            data["edited"] = self._fmt(obj.edited)

        if obj.observatory.exists():
            data["observatory"] = ObservatorySerializer(obj.observatory.all(), many=True).data

        return data

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data.pop("observatory", None)

        if data.get("orbital_elements") is None:
            data.pop("orbital_elements", None)

        if data.get("state_vector") is None:
            data.pop("state_vector", None)

        return data



class ObservationUpdateSerializer(serializers.ModelSerializer):
    observatory = ObservatorySerializer(many=True, required=False)
    metadata = serializers.JSONField(write_only=True)

    class Meta:
        model = Observation
        fields = [
            "target_body_name",
            "center_body_name",
            "epoch",
            "orbital_elements",
            "state_vector",
            "observatory",
            "metadata",
        ]

    def validate(self, attrs):
        orbital_elements = attrs.get("orbital_elements")
        state_vector = attrs.get("state_vector")
        metadata = attrs.get("metadata", {})

        if not orbital_elements and not state_vector:
            raise serializers.ValidationError(
                "At least one of orbital_elements or state_vector must be provided."
            )

        if "record_payload" not in metadata or not metadata["record_payload"]:
            raise serializers.ValidationError(
                {"metadata": "record_payload is required."}
            )

        return attrs

    def update(self, instance, validated_data):
        observatory_data = validated_data.pop("observatory", None)
        metadata = validated_data.pop("metadata")

        instance.target_body_name = validated_data["target_body_name"]
        instance.center_body_name = validated_data["center_body_name"]
        instance.epoch = validated_data["epoch"]
        instance.orbital_elements = validated_data.get("orbital_elements")
        instance.state_vector = validated_data.get("state_vector")
        instance.record_payload = metadata["record_payload"]
        instance.update_reason = metadata.get("update_reason", "N/A")
        instance.edited = timezone.now()
        instance.save()

        if observatory_data is not None:
            instance.observatory.all().delete()
            for obs in observatory_data:
                Observatory.objects.create(observation=instance, **obs)

        return instance


class CollectionCreateSerializer(serializers.Serializer):
    message_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False
    )

    def create(self, validated_data):
        request = self.context["request"]
        message_ids = validated_data.get("message_ids", [])

        collection = Collection.objects.create(owner=request.user)

        if message_ids:
            observations = Observation.objects.filter(id__in=message_ids)
            collection.observations.add(*observations)

        return collection

class CollectionAddSerializer(serializers.Serializer):
    collection_id = serializers.IntegerField()
    message_ids = serializers.ListField(
        child=serializers.IntegerField()
    )

    def validate(self, attrs):
        request = self.context["request"]
        collection_id = attrs["collection_id"]

        try:
            collection = Collection.objects.get(id=collection_id, owner=request.user)
        except Collection.DoesNotExist:
            raise serializers.ValidationError("Collection not found.")

        attrs["collection"] = collection
        return attrs

    def save(self, **kwargs):
        collection = self.validated_data["collection"]
        message_ids = self.validated_data["message_ids"]

        observations = Observation.objects.filter(id__in=message_ids)
        collection.observations.add(*observations)

        return collection


class PartialObservationSerializer(serializers.Serializer):
    target_body_name = serializers.CharField(max_length=500)
    center_body_name = serializers.CharField(max_length=500)
    epoch = serializers.DateTimeField()

    orbital_elements = serializers.JSONField(required=False)
    state_vector = serializers.JSONField(required=False)

    observatory = ObservatorySerializer(many=True, required=False)
    metadata = serializers.JSONField()

    def validate(self, attrs):
        has_orbital = "orbital_elements" in attrs and attrs["orbital_elements"] is not None
        has_state = "state_vector" in attrs and attrs["state_vector"] is not None

        if has_orbital == has_state:
            raise serializers.ValidationError(
                "Provide exactly one of orbital_elements or state_vector."
            )

        metadata = attrs.get("metadata", {})
        if "record_payload" not in metadata or not metadata["record_payload"]:
            raise serializers.ValidationError(
                {"metadata": "record_payload is required."}
            )

        return attrs






































