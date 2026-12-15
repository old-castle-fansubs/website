from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from oc_website.models import Project, ProjectScreenshot

IMAGE_SUFFIXES = {".webp", ".png", ".jpg", ".jpeg"}


class Command(BaseCommand):
    help = (
        "Replace the screenshots of each project that has a folder named "
        "after its slug in the given directory, in file name order."
    )

    def add_arguments(self, parser) -> None:
        parser.add_argument("directory", type=Path)

    @transaction.atomic
    def handle(self, directory: Path, **options) -> None:
        if not directory.is_dir():
            raise CommandError(f"{directory} is not a directory")
        for folder in sorted(p for p in directory.iterdir() if p.is_dir()):
            project = Project.objects.filter(slug=folder.name).first()
            if not project:
                self.stderr.write(f"no project with slug {folder.name}")
                continue
            images = sorted(
                p
                for p in folder.iterdir()
                if p.suffix.lower() in IMAGE_SUFFIXES
            )
            for old in project.screenshots.all():
                old.image.delete(save=False)
                old.delete()
            for order, path in enumerate(images):
                with path.open("rb") as handle:
                    ProjectScreenshot.objects.create(
                        project=project,
                        order=order,
                        image=File(
                            handle, name=f"{project.slug}-{order}{path.suffix}"
                        ),
                    )
            self.stdout.write(f"{project.slug}: {len(images)} screenshots")
