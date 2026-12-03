import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.ml_models.models import MLModel


class Command(BaseCommand):
    help = "Register trained model manifests in the database and activate the newest version per task."

    def add_arguments(self, parser):
        parser.add_argument("--manifest", type=Path, default=settings.ML_ARTIFACTS_DIR / "manifest.json")
        parser.add_argument("--activate", action="store_true", default=True)

    def handle(self, *args, **options):
        manifest_path = Path(options["manifest"])
        if not manifest_path.exists():
            raise CommandError(f"Model manifest not found: {manifest_path}")
        with manifest_path.open("r", encoding="utf-8") as handle:
            manifest = json.load(handle)
        if not isinstance(manifest, dict):
            raise CommandError("Model manifest must be a JSON object keyed by task.")
        registered = []
        for task, entry in manifest.items():
            name = entry.get("name") or task
            version = str(entry.get("version") or "1.0.0")
            trained_at = parse_datetime(entry.get("trained_at", "")) or timezone.now()
            metrics = entry.get("metrics") or {}
            metadata = entry.get("metadata") or {}
            metadata.update(
                {
                    "metrics_file": entry.get("metrics_file", ""),
                    "labels_file": entry.get("labels_file", ""),
                    "dataset": entry.get("dataset", {}),
                }
            )
            if options.get("activate"):
                MLModel.objects.filter(task=task, is_active=True).exclude(name=name, version=version).update(
                    is_active=False,
                    status=MLModel.Status.INACTIVE,
                )
            model, created = MLModel.objects.update_or_create(
                name=name,
                version=version,
                defaults={
                    "task": task,
                    "algorithm": entry.get("algorithm", ""),
                    "artifact_path": entry.get("artifact_file", ""),
                    "metrics": metrics,
                    "dataset_info": entry.get("dataset", {}),
                    "features": entry.get("features", []),
                    "metadata": metadata,
                    "status": MLModel.Status.ACTIVE,
                    "is_active": bool(options.get("activate")),
                    "trained_at": trained_at,
                    "description": entry.get("description", ""),
                },
            )
            registered.append({"name": model.name, "version": model.version, "task": model.task, "created": created})
            self.stdout.write(self.style.SUCCESS(f"Registered {model.name} v{model.version} ({model.task})"))
        self.stdout.write(self.style.SUCCESS(f"Synced {len(registered)} model record(s)."))
