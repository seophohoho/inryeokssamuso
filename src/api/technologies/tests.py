from importlib import import_module

from django.apps import apps
from django.test import TestCase

from technologies.models import Technology

migration = import_module("technologies.migrations.0002_fill_technologies")
expansion = import_module("technologies.migrations.0003_expand_technologies")
aws = import_module("technologies.migrations.0004_aws_technologies")


class FillTest(TestCase):
    def test_every_name_is_listed_once(self):
        self.assertEqual(
            sorted(Technology.objects.values_list("name", flat=True)),
            sorted(migration.NAMES + expansion.NAMES + aws.NAMES),
        )

    def test_names_already_saved_are_left_alone(self):
        Technology.objects.all().delete()
        saved = Technology.objects.create(name="python")
        migration.fill(apps, None)
        self.assertEqual(Technology.objects.filter(name__iexact="python").get(), saved)
        self.assertEqual(Technology.objects.count(), len(migration.NAMES))

    def test_expansion_preserves_existing_ids(self):
        saved = Technology.objects.get(name="Wireshark")
        saved.name = "wireshark"
        saved.save()
        expansion.fill(apps, None)
        self.assertEqual(Technology.objects.get(name__iexact="Wireshark"), saved)

    def test_aws_fill_preserves_selected_services(self):
        saved = Technology.objects.get(name="Amazon EC2")
        aws.fill(apps, None)
        self.assertEqual(Technology.objects.get(name="Amazon EC2"), saved)
        self.assertEqual(Technology.objects.filter(name__iexact="Amazon EKS").count(), 1)
