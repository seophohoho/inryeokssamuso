from importlib import import_module

from django.apps import apps
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from accounts.models import User
from technologies import selectors
from technologies.models import Technology, TechnologyAlias

migration = import_module("technologies.migrations.0002_fill_technologies")
expansion = import_module("technologies.migrations.0003_expand_technologies")
aws = import_module("technologies.migrations.0004_aws_technologies")
aliases = import_module("technologies.migrations.0005_seed_aliases")


class FillTest(TestCase):
    def test_every_name_is_listed_once(self):
        self.assertEqual(
            sorted(Technology.objects.values_list("name", flat=True)),
            sorted(migration.NAMES + expansion.NAMES + aws.NAMES),
        )

    def test_names_already_saved_are_left_alone(self):
        TechnologyAlias.objects.all().delete()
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


class SeedAliasTest(TestCase):
    def test_every_seeded_alias_points_to_a_listed_technology(self):
        names = set(Technology.objects.values_list("name", flat=True))
        self.assertEqual([target for _, target in aliases.ALIASES if target not in names], [])
        self.assertEqual(TechnologyAlias.objects.count(), len(aliases.ALIASES))

    def test_aliases_are_unique_ignoring_case(self):
        lowered = [name.lower() for name, _ in aliases.ALIASES]
        self.assertEqual(len(lowered), len(set(lowered)))

    def test_spelling_variants_never_point_to_two_technologies(self):
        def key(value):
            return value.casefold().translate(str.maketrans("", "", " \t.-_'"))

        owners = {}
        rows = [(name, name) for name in Technology.objects.values_list("name", flat=True)]
        rows += [(alias.alias, alias.technology.name) for alias in TechnologyAlias.objects.select_related("technology")]
        for text, target in rows:
            self.assertEqual(owners.setdefault(key(text), target), target, text)

    def test_seeding_again_changes_nothing(self):
        before = TechnologyAlias.objects.count()
        aliases.seed(apps, None)
        self.assertEqual(TechnologyAlias.objects.count(), before)

    def test_existing_alias_is_not_overwritten(self):
        TechnologyAlias.objects.all().delete()
        other = Technology.objects.get(name="Java")
        TechnologyAlias.objects.create(technology=other, alias="스프링")
        aliases.seed(apps, None)
        self.assertEqual(TechnologyAlias.objects.get(alias="스프링").technology, other)


class ListApiTest(TestCase):
    def test_every_technology_comes_with_its_aliases(self):
        client = APIClient()
        client.force_authenticate(user=User(nickname="viewer"))
        response = client.get("/api/v1/technologies")
        self.assertEqual(response.status_code, 200)
        items = {item["name"]: item for item in response.data["data"]}
        self.assertEqual(len(items), Technology.objects.count())
        self.assertEqual(items["Kubernetes"]["aliases"], ["K8s", "쿠버네티스"])
        self.assertEqual(items["JavaScript"]["aliases"], ["JS", "자바스크립트"])
        self.assertEqual(items["Wireshark"]["aliases"], [])

    def test_query_count_does_not_grow_with_rows(self):
        with self.assertNumQueries(2):
            selectors.list_technologies()


class DocumentTest(SimpleTestCase):
    def test_documents_indexed_before_aliases_get_an_empty_list(self):
        old = {"id": "1", "name": "Vue"}
        new = {"id": "2", "name": "Go", "aliases": ["Golang"]}
        self.assertEqual(selectors.from_document([old, new]), [{**old, "aliases": []}, new])
        self.assertEqual(selectors.from_document(None), [])
