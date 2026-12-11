from datetime import date

from rest_framework import serializers

from .models import ProcessingJob


class ReviewImportRowSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=64)
    review_date = serializers.DateField()
    city = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    platform = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    rating = serializers.IntegerField(min_value=1, max_value=5)
    review_text = serializers.CharField(trim_whitespace=False, allow_blank=True)

    def validate_external_id(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("review ID is required.")
        return value


class ProcessingJobSerializer(serializers.ModelSerializer):
    progress = serializers.SerializerMethodField()
    error = serializers.SerializerMethodField()

    class Meta:
        model = ProcessingJob
        fields = [
            "id",
            "status",
            "review_count",
            "processed_count",
            "failed_count",
            "classification_count",
            "progress",
            "llm_configured",
            "error",
            "created_at",
            "started_at",
            "finished_at",
        ]

    def get_progress(self, obj):
        return obj.progress_pct

    def get_error(self, obj):
        if obj.status == ProcessingJob.Status.FAILED:
            return "Classification failed. Review the worker logs if operational access is available."
        if not obj.error:
            return ""
        if "deterministic FallbackProvider" in obj.error or "no LLM API key" in obj.error:
            return "No API key was available; the deterministic local fallback was used."
        if "batch error" in obj.error:
            return "One or more provider batches used the safe fallback."
        return "Classification notes are available to operational workers only."
