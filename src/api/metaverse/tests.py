import threading
import uuid
from datetime import UTC, datetime, timedelta
from unittest import mock

import jwt
from cryptography.fernet import Fernet
from django.conf import settings
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from accounts import services as account_services
from accounts.models import User
from common.exceptions import ApiError
from github_data import crypto
from github_data.models import GithubAccount, GithubAuthorization
from metaverse import catalog, selectors, services
from metaverse.models import (
    Character,
    CharacterPosition,
    ChatMessage,
    DrinkOrder,
    GachaGrade,
    GachaDraw,
    GachaPull,
    GachaTicketGrant,
    Pet,
    PointTransaction,
    StudySession,
)
from profiles.models import Profile
from recruitment.models import RecruitmentPost

PAID_TOP = "top/male_hoodie"
OTHER_TOP = "top/male_coat"
STARTER_TOP = "top/male_tee"
OTHER_STARTER_TOP = "top/male_graphic"
HAT = "hat/cap"
STARTER_LAPTOP = "laptop/basic"
PAID_LAPTOP = "laptop/baekbook"
VEHICLE = "vehicle/kart"
PET = "pet/puppy"
OTHER_PET = "pet/chick"
STARTER_KEYS = {"hair/male_crop", "top/male_tee", "bottom/male_jeans", "shoes/male_sneakers", STARTER_LAPTOP}
DRINK = "latte"
OTHER_DRINK = "energy_drink"
SKIN = "#dea57c"

OUTFIT = {
    "hair": "male_crop",
    "hair_color": None,
    "hat": None,
    "glasses": None,
    "top": "male_tee",
    "bottom": "male_jeans",
    "shoes": "male_sneakers",
}
SAVED_OUTFIT = {**OUTFIT, "laptop": "basic", "vehicle": None, "vehicle_color": None, "riding": False}
FEMALE_OUTFIT = {
    **OUTFIT,
    "hair": "female_pixie",
    "top": "female_tee",
    "bottom": "female_jeans",
    "shoes": "female_sneakers",
}


def make_user(name="buyer"):
    now = timezone.now()
    return User.objects.create(
        login_id=name, nickname=name, mattermost_username=name, mattermost_verified_at=now, privacy_consented_at=now
    )


def give_points(user, amount):
    PointTransaction.objects.create(user=user, kind=PointTransaction.Kind.STUDY, amount=amount)


class CatalogTest(SimpleTestCase):
    def test_every_item_has_a_known_slot_avatar_and_price(self):
        for item_key, item in catalog.items().items():
            self.assertEqual(item_key.split("/")[0], item["slot"])
            self.assertIn(item["slot"], (*catalog.SLOTS, catalog.PET_SLOT))
            self.assertTrue(set(item["avatar_keys"]) <= catalog.avatar_keys())
            self.assertGreater(item["price"], 0)

    def test_every_drink_has_a_name_and_a_price(self):
        self.assertIn(DRINK, catalog.drinks())
        for drink in catalog.drinks().values():
            self.assertTrue(drink["name"])
            self.assertGreater(drink["price"], 0)

    def test_every_drink_has_an_effect_and_a_length(self):
        for drink in catalog.drinks().values():
            self.assertGreater(drink["minutes"], 0)
            self.assertTrue(drink["study_bonus_per_minute"] > 0 or drink["speed_multiplier"] > 1)

    def test_every_avatar_can_win_every_grade(self):
        grades = catalog.gacha()["grades"]
        self.assertEqual(sum(each["percent"] for each in grades), 100)
        self.assertEqual({each["grade"] for each in grades}, set(GachaGrade.values))
        self.assertGreater(catalog.gacha()["draw_price"], 0)
        self.assertGreater(catalog.gacha()["daily_ticket_count"], 0)
        for avatar_key in catalog.avatar_keys():
            pools = [catalog.gacha_pool(avatar_key, each["grade"]) for each in grades]
            self.assertTrue(all(pools), avatar_key)
            wearable = [key for key, item in catalog.items().items() if avatar_key in item["avatar_keys"]]
            self.assertCountEqual([key for pool in pools for key in pool], wearable)

    def test_every_gacha_event_has_its_own_key(self):
        events = catalog.gacha()["events"]
        self.assertEqual(len({event["event_key"] for event in events}), len(events))
        for event in events:
            self.assertGreater(event["ticket_count"], 0)

    def test_the_starter_laptop_is_the_default(self):
        self.assertEqual(catalog.default_laptop(), "basic")
        self.assertEqual(catalog.full_outfit(OUTFIT), SAVED_OUTFIT)
        self.assertEqual(catalog.full_outfit({**OUTFIT, "laptop": "baekbook"})["laptop"], "baekbook")

    def test_every_avatar_has_starter_clothes_and_a_laptop(self):
        for avatar_key in catalog.avatar_keys():
            slots = {
                item["slot"]
                for item_key, item in catalog.items().items()
                if catalog.is_starter(item_key) and avatar_key in item["avatar_keys"]
            }
            self.assertEqual(slots, {"hair", "top", "bottom", "shoes", "laptop"})

    def test_all_clothes_share_one_price(self):
        slots = ("hair", "hat", "glasses", "top", "bottom", "shoes")
        prices = {item["price"] for item in catalog.items().values() if item["slot"] in slots}
        self.assertEqual(len(prices), 1)

    def test_pets_are_not_worn(self):
        self.assertNotIn(catalog.PET_SLOT, catalog.SLOTS)
        self.assertNotIn(catalog.PET_SLOT, catalog.full_outfit({**OUTFIT, "pet": "puppy"}))

    def test_clothes_are_common_and_vehicles_and_pets_are_not(self):
        for item_key, item in catalog.items().items():
            if item["slot"] in ("vehicle", catalog.PET_SLOT):
                self.assertNotEqual(item["grade"], "COMMON", item_key)
            elif item["slot"] != "laptop":
                self.assertEqual(item["grade"], "COMMON", item_key)


class ApiCase(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)


class LoginRequiredTest(APITestCase):
    def test_all_endpoints_need_login(self):
        for method, path in [
            ("get", "/api/v1/me/character"),
            ("put", "/api/v1/me/character"),
            ("delete", "/api/v1/me/pending-guides/MOVE"),
            ("get", "/api/v1/me/items"),
            ("post", "/api/v1/me/items"),
            ("get", "/api/v1/me/pets"),
            ("patch", "/api/v1/me/pets/puppy"),
            ("put", "/api/v1/me/active-pet"),
            ("post", "/api/v1/me/drink-orders"),
            ("get", "/api/v1/me/gacha"),
            ("post", "/api/v1/me/gacha/pulls"),
            ("post", "/api/v1/realtime/tickets"),
            ("get", "/api/v1/chat-messages?channel_no=1"),
        ]:
            response = getattr(self.client, method)(path, {}, format="json")
            self.assertEqual(response.status_code, 401, path)


class CharacterTest(ApiCase):
    path = "/api/v1/me/character"

    def put(self, avatar_key="base", skin_color=SKIN, **changes):
        body = {"avatar_key": avatar_key, "skin_color": skin_color, "outfit": {**OUTFIT, **changes}}
        if not Character.objects.filter(user=self.user).exists():
            body["nickname"] = self.user.nickname
        return self.client.put(self.path, body, format="json")

    def test_missing_character_is_404(self):
        self.assert_error(self.client.get(self.path), 404, "NOT_FOUND")

    def test_starter_outfit_is_saved_and_read_back(self):
        self.assertEqual(self.put(hair_color="#a1b2c3").status_code, 200)
        data = self.client.get(self.path).data["data"]
        self.assertEqual(data["avatar_key"], "base")
        self.assertEqual(data["skin_color"], SKIN)
        self.assertEqual(data["outfit"], {**SAVED_OUTFIT, "hair_color": "#a1b2c3"})

    def test_skin_color_is_saved_and_changed(self):
        self.assertEqual(self.put(skin_color="#3a2b1c").data["data"]["skin_color"], "#3a2b1c")
        self.assertEqual(self.put(skin_color="#00ff80").status_code, 200)
        self.assertEqual(self.client.get(self.path).data["data"]["skin_color"], "#00ff80")
        self.assertEqual(Character.objects.get().skin_color, "#00ff80")

    def test_saving_twice_keeps_one_row(self):
        self.put()
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, HAT)
        self.assertEqual(self.put(hat="cap").status_code, 200)
        self.assertEqual(Character.objects.count(), 1)
        self.assertEqual(Character.objects.get().outfit["hat"], "cap")

    def test_avatar_is_chosen_only_once(self):
        self.assertEqual(self.put(avatar_key="base_female", **FEMALE_OUTFIT).status_code, 200)
        self.assert_error(self.put(), 409, "AVATAR_LOCKED")
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, HAT)
        self.assertEqual(self.put(avatar_key="base_female", **{**FEMALE_OUTFIT, "hat": "cap"}).status_code, 200)
        character = Character.objects.get()
        self.assertEqual(character.avatar_key, "base_female")
        self.assertEqual(character.outfit["hat"], "cap")

    def test_unbought_clothes_are_refused(self):
        self.put()
        self.assert_error(self.put(top="male_hoodie"), 409, "ITEM_NOT_OWNED")
        self.assertEqual(Character.objects.get().outfit["top"], "male_tee")

    def test_bought_clothes_are_accepted(self):
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, PAID_TOP)
        self.assertEqual(self.put(top="male_hoodie").status_code, 200)

    def test_first_character_gives_only_the_chosen_clothes_and_points(self):
        self.put()
        items = selectors.get_my_items(self.user.pk)
        self.assertEqual(items["points"], 60)
        self.assertEqual(set(items["item_keys"]), STARTER_KEYS)
        grants = PointTransaction.objects.filter(user=self.user, kind=PointTransaction.Kind.GRANT)
        self.assertEqual(sorted(grants.values_list("amount", flat=True)), [0, 0, 0, 0, 0, 60])

    def test_saving_again_gives_nothing_more(self):
        self.put()
        self.assertEqual(self.put(hair_color="#a1b2c3").status_code, 200)
        self.assertEqual(selectors.get_point_balance(self.user.pk), 60)
        self.assertEqual(PointTransaction.objects.count(), 6)

    def test_unchosen_starter_clothes_must_be_bought(self):
        self.put()
        self.assert_error(self.put(top="male_graphic"), 409, "ITEM_NOT_OWNED")
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, OTHER_STARTER_TOP)
        self.assertEqual(self.put(top="male_graphic").status_code, 200)

    def test_first_character_can_wear_any_hair_top_and_bottom(self):
        self.assertEqual(self.put(hair="male_spiky", top="male_hoodie", bottom="male_wide").status_code, 200)
        items = selectors.get_my_items(self.user.pk)
        self.assertEqual(items["points"], 60)
        self.assertEqual(
            set(items["item_keys"]),
            {"hair/male_spiky", "top/male_hoodie", "bottom/male_wide", "shoes/male_sneakers", STARTER_LAPTOP},
        )

    def test_first_character_cannot_wear_other_slots_outside_the_starter_set(self):
        for changes in (
            {"hat": "cap"},
            {"glasses": "wire"},
            {"shoes": "male_hightops"},
            {"laptop": "baekbook"},
            {"vehicle": "kart"},
        ):
            self.assert_error(self.put(**changes), 409, "ITEM_NOT_OWNED")
        self.assertFalse(Character.objects.exists())
        self.assertFalse(PointTransaction.objects.exists())

    def test_bought_hats_are_saved_and_read_back(self):
        self.put()
        give_points(self.user, 1000)
        for hat in ("crown", "bucket_gingham"):
            with self.subTest(hat=hat):
                self.assert_error(self.put(hat=hat), 409, "ITEM_NOT_OWNED")
                services.buy_item(self.user.pk, f"hat/{hat}")
                self.assertEqual(self.put(hat=hat).status_code, 200)
                self.assertEqual(self.client.get(self.path).data["data"]["outfit"]["hat"], hat)

    def test_bought_laptop_is_saved_and_read_back(self):
        self.put()
        self.assert_error(self.put(laptop="baekbook"), 409, "ITEM_NOT_OWNED")
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, PAID_LAPTOP)
        self.assertEqual(self.put(laptop="baekbook").status_code, 200)
        self.assertEqual(self.client.get(self.path).data["data"]["outfit"]["laptop"], "baekbook")
        self.assertEqual(Character.objects.get().outfit["laptop"], "baekbook")

    def test_laptop_left_out_becomes_the_starter_one(self):
        self.put()
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, PAID_LAPTOP)
        self.put(laptop="baekbook")
        self.assertEqual(self.put().data["data"]["outfit"]["laptop"], "basic")

    def test_first_character_with_a_bought_laptop_is_not_given_the_starter_one(self):
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, PAID_LAPTOP)
        self.assertEqual(self.put(laptop="baekbook").status_code, 200)
        self.assertNotIn(STARTER_LAPTOP, selectors.get_my_items(self.user.pk)["item_keys"])
        self.assert_error(self.put(), 409, "ITEM_NOT_OWNED")

    def test_bought_vehicle_is_saved_and_read_back(self):
        self.put()
        self.assert_error(self.put(vehicle="kart"), 409, "ITEM_NOT_OWNED")
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, VEHICLE)
        self.assertEqual(self.put(vehicle="kart").status_code, 200)
        self.assertEqual(self.client.get(self.path).data["data"]["outfit"]["vehicle"], "kart")
        self.assertEqual(Character.objects.get().outfit["vehicle"], "kart")

    def test_vehicle_color_is_saved_and_read_back(self):
        self.put()
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, VEHICLE)
        self.assertEqual(self.put(vehicle="kart", vehicle_color="#ffd67a").status_code, 200)
        self.assertEqual(self.client.get(self.path).data["data"]["outfit"]["vehicle_color"], "#ffd67a")
        self.assertEqual(Character.objects.get().outfit["vehicle_color"], "#ffd67a")
        self.assertIsNone(self.put(vehicle="kart").data["data"]["outfit"]["vehicle_color"])
        self.assertIsNone(self.put(vehicle="kart", vehicle_color=None).data["data"]["outfit"]["vehicle_color"])

    def test_vehicle_left_out_or_empty_gets_off(self):
        self.put()
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, VEHICLE)
        for changes in ({}, {"vehicle": None}):
            self.put(vehicle="kart")
            self.assertIsNone(self.put(**changes).data["data"]["outfit"]["vehicle"])
            self.assertIsNone(Character.objects.get().outfit["vehicle"])

    def test_getting_off_keeps_the_vehicle(self):
        self.put()
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, VEHICLE)
        for riding in (True, False, True):
            outfit = self.put(vehicle="kart", riding=riding).data["data"]["outfit"]
            self.assertEqual((outfit["vehicle"], outfit["riding"]), ("kart", riding))
            self.assertIs(Character.objects.get().outfit["riding"], riding)

    def test_a_vehicle_saved_without_riding_is_ridden(self):
        self.put()
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, VEHICLE)
        self.assertIs(self.put(vehicle="kart").data["data"]["outfit"]["riding"], True)
        Character.objects.update(outfit={**OUTFIT, "vehicle": "kart"})
        self.assertIs(self.client.get(self.path).data["data"]["outfit"]["riding"], True)

    def test_nobody_rides_without_a_vehicle(self):
        self.put()
        self.assertIs(self.put(riding=True).data["data"]["outfit"]["riding"], False)
        self.assertIs(Character.objects.get().outfit["riding"], False)

    def test_character_saved_before_laptops_reads_the_starter_one(self):
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        self.assertEqual(self.client.get(self.path).data["data"]["outfit"], SAVED_OUTFIT)

    def test_clothes_of_another_body_are_refused(self):
        self.assert_error(self.put(top="female_tee"), 400, "UNKNOWN_ITEM")
        self.assert_error(self.put(avatar_key="base_female"), 400, "UNKNOWN_ITEM")

    def test_unknown_names_are_refused(self):
        self.assert_error(self.put(avatar_key="ghost"), 400, "UNKNOWN_AVATAR")
        self.assert_error(self.put(hat="unknown_hat"), 400, "UNKNOWN_ITEM")
        self.assert_error(self.put(laptop="abacus"), 400, "UNKNOWN_ITEM")
        self.assert_error(self.put(vehicle="tank"), 400, "UNKNOWN_ITEM")

    def test_bad_shape_is_refused(self):
        self.assert_error(self.put(hair_color="red"), 400, "VALIDATION_ERROR")
        self.assert_error(self.put(vehicle_color="red"), 400, "VALIDATION_ERROR")
        self.assert_error(self.put(riding=None), 400, "VALIDATION_ERROR")
        self.assert_error(self.put(top=None), 400, "VALIDATION_ERROR")
        self.assert_error(self.client.put(self.path, {"avatar_key": "base"}, format="json"), 400, "VALIDATION_ERROR")

    def test_bad_skin_color_is_refused(self):
        for skin_color in ("red", "#DEA57C", "#dea57", "#dea57c0", "", None):
            self.assert_error(self.put(skin_color=skin_color), 400, "VALIDATION_ERROR")
        body = {"avatar_key": "base", "outfit": OUTFIT, "nickname": self.user.nickname}
        self.assert_error(self.client.put(self.path, body, format="json"), 400, "VALIDATION_ERROR")
        self.assertFalse(Character.objects.exists())


class NicknameTest(ApiCase):
    path = "/api/v1/me/character"

    def put(self, **body):
        return self.client.put(
            self.path, {"avatar_key": "base", "skin_color": SKIN, "outfit": OUTFIT, **body}, format="json"
        )

    def test_first_character_needs_a_nickname(self):
        self.assert_error(self.put(), 400, "NICKNAME_REQUIRED")
        self.assertFalse(Character.objects.exists())

    def test_first_character_sets_the_nickname_and_refreshes_search(self):
        long_ago = timezone.now() - timedelta(days=1)
        profile = Profile.objects.create(user=self.user, participation_status="SEEKING")
        post = RecruitmentPost.objects.create(
            author=self.user, kind="OTHER", title="구합니다", description="설명", roles=[], status="OPEN"
        )
        Profile.objects.filter(pk=profile.pk).update(updated_at=long_ago)
        RecruitmentPost.objects.filter(pk=post.pk).update(updated_at=long_ago)
        self.assertEqual(self.put(nickname="새 이름").status_code, 200)
        self.user.refresh_from_db()
        profile.refresh_from_db()
        post.refresh_from_db()
        self.assertEqual(self.user.nickname, "새 이름")
        self.assertGreater(profile.updated_at, long_ago)
        self.assertGreater(post.updated_at, long_ago)

    def test_taken_nickname_saves_nothing(self):
        make_user("seller")
        self.assert_error(self.put(nickname="seller"), 409, "NICKNAME_TAKEN")
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "buyer")
        self.assertFalse(Character.objects.exists())

    def test_first_nickname_cannot_be_the_mattermost_name_of_others(self):
        User.objects.filter(pk=make_user("seller").pk).update(nickname="판매자")
        self.assert_error(self.put(nickname="seller"), 409, "NICKNAME_TAKEN")
        self.assertFalse(Character.objects.exists())

    def test_nameless_user_with_a_character_names_themselves_again(self):
        self.put(nickname="처음")
        User.objects.filter(pk=self.user.pk).update(nickname=None, nickname_change_count=2)
        self.user.refresh_from_db()
        self.assert_error(self.put(), 400, "NICKNAME_REQUIRED")
        self.assert_error(self.client.post("/api/v1/realtime/tickets"), 409, "NICKNAME_REQUIRED")
        self.assertEqual(self.put(nickname="다시").status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual((self.user.nickname, self.user.nickname_change_count), ("다시", 2))
        self.assert_error(self.put(nickname="또"), 409, "NICKNAME_LOCKED")

    def test_nickname_is_set_only_once(self):
        self.put(nickname="처음")
        self.assert_error(self.put(nickname="나중"), 409, "NICKNAME_LOCKED")
        self.assertEqual(self.put().status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "처음")

    def test_blank_and_long_nicknames_are_refused(self):
        self.assert_error(self.put(nickname="   "), 400, "VALIDATION_ERROR")
        self.assert_error(self.put(nickname="가" * 31), 400, "VALIDATION_ERROR")


class OnboardingCompletionTest(ApiCase):
    path = "/api/v1/me/onboarding/completion"

    def setUp(self):
        super().setUp()
        Profile.objects.create(user=self.user, participation_status="SEEKING")

    def post(self, answers, **character):
        saved = {"avatar_key": "base", "skin_color": "#3a2b1c", "outfit": OUTFIT, **character}
        body = {"answers": answers, "character": saved}
        return self.client.post(self.path, body, format="json")

    def assert_nothing_saved(self):
        profile = Profile.objects.get(user=self.user)
        self.assertIsNone(profile.onboarded_at)
        self.assertIsNone(profile.campus)
        self.assertFalse(Character.objects.exists())
        self.assertFalse(GithubAccount.objects.exists())
        self.assertFalse(PointTransaction.objects.exists())

    def authorize_github(self):
        GithubAuthorization.objects.create(
            user=self.user,
            github_user_id=1,
            login="octocat",
            access_token_encrypted=crypto.encrypt("token"),
            expires_at=timezone.now() + timedelta(minutes=30),
        )

    @override_settings(GITHUB_TOKEN_ENCRYPTION_KEY=Fernet.generate_key().decode())
    def test_answers_and_character_are_saved_together(self):
        self.authorize_github()
        answers = {"github": "connect", "github_consent": True, "campus": "DAEJEON"}
        self.assertEqual(self.post(answers, nickname="새 이름").status_code, 200)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.campus, "DAEJEON")
        self.assertIsNotNone(profile.onboarded_at)
        self.assertEqual(GithubAccount.objects.get(user=self.user).login, "octocat")
        self.assertEqual(Character.objects.get(user=self.user).avatar_key, "base")
        self.assertEqual(Character.objects.get(user=self.user).skin_color, "#3a2b1c")
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "새 이름")

    def test_empty_answers_finish_onboarding(self):
        self.assertEqual(self.post({}, nickname="새 이름").status_code, 200)
        self.assertIsNotNone(Profile.objects.get(user=self.user).onboarded_at)
        items = selectors.get_my_items(self.user.pk)
        self.assertEqual(items["points"], 60)
        self.assertEqual(set(items["item_keys"]), STARTER_KEYS)

    @override_settings(GITHUB_TOKEN_ENCRYPTION_KEY=Fernet.generate_key().decode())
    def test_taken_nickname_saves_nothing(self):
        make_user("seller")
        self.authorize_github()
        response = self.post(
            {"github": "connect", "github_consent": True, "campus": "DAEJEON"}, nickname="seller"
        )
        self.assert_error(response, 409, "NICKNAME_TAKEN")
        self.assert_nothing_saved()

    def test_rejoined_user_names_themselves_and_keeps_profile_and_clothes(self):
        self.assertEqual(self.post({"campus": "DAEJEON"}, nickname="처음").status_code, 200)
        points = PointTransaction.objects.count()
        User.objects.filter(pk=self.user.pk).update(nickname=None)
        self.assertEqual(self.post({}, nickname="다시").status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "다시")
        self.assertEqual(Profile.objects.get(user=self.user).campus, "DAEJEON")
        self.assertEqual(PointTransaction.objects.count(), points)

    def test_missing_github_authorization_saves_nothing(self):
        response = self.post({"github": "connect", "github_consent": True}, nickname="새 이름")
        self.assert_error(response, 400, "GITHUB_AUTHORIZATION_REQUIRED")
        self.assert_nothing_saved()

    def test_failed_answers_roll_back_the_character_and_nickname(self):
        with mock.patch("profiles.services.apply_onboarding", side_effect=ApiError("NOT_FOUND", "프로필이 없습니다.", 404)):
            self.assert_error(self.post({}, nickname="새 이름"), 404, "NOT_FOUND")
        self.user.refresh_from_db()
        self.assertEqual(self.user.nickname, "buyer")
        self.assert_nothing_saved()

    def test_answer_errors_name_the_field(self):
        response = self.post({"campus": "MARS"}, nickname="새 이름")
        self.assert_error(response, 400, "VALIDATION_ERROR")
        self.assertIn("answers.campus", response.data["error"]["fields"])
        self.assert_nothing_saved()


class PendingGuideTest(ApiCase):
    path = "/api/v1/me/pending-guides/"

    def make_character(self, user, **values):
        return Character.objects.create(user=user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT, **values)

    def pending(self):
        return self.client.get("/api/v1/me/character").data["data"]["pending_guides"]

    def test_first_character_has_every_guide_left(self):
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, "새 이름")
        self.assertEqual(self.pending(), ["MOVE", "BOARD", "STUDY"])

    def test_character_made_before_guides_has_none_left(self):
        self.make_character(self.user)
        self.assertEqual(self.pending(), [])

    def test_a_closed_guide_is_taken_off_and_others_stay(self):
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, "새 이름")
        self.assertEqual(self.client.delete(self.path + "BOARD").status_code, 200)
        self.assertEqual(self.pending(), ["MOVE", "STUDY"])

    def test_closing_twice_changes_nothing(self):
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, "새 이름")
        for _ in range(2):
            self.assertEqual(self.client.delete(self.path + "MOVE").status_code, 200)
        self.assertEqual(self.pending(), ["BOARD", "STUDY"])

    def test_changing_clothes_does_not_bring_guides_back(self):
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, "새 이름")
        services.finish_guide(self.user.pk, "MOVE")
        services.save_character(self.user.pk, "base", "#3a2b1c", OUTFIT)
        self.assertEqual(self.pending(), ["BOARD", "STUDY"])

    def test_other_users_guides_stay(self):
        other = self.make_character(make_user("other"), pending_guides=["MOVE"])
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, "새 이름")
        self.client.delete(self.path + "MOVE")
        other.refresh_from_db()
        self.assertEqual(other.pending_guides, ["MOVE"])

    def test_unknown_guide_is_refused(self):
        self.make_character(self.user)
        self.assert_error(self.client.delete(self.path + "FLY"), 400, "UNKNOWN_GUIDE")

    def test_needs_a_character(self):
        self.assert_error(self.client.delete(self.path + "MOVE"), 404, "NOT_FOUND")


class ShopTest(ApiCase):
    path = "/api/v1/me/items"

    def buy(self, item_key):
        return self.client.post(self.path, {"item_key": item_key}, format="json")

    def test_new_user_has_nothing(self):
        self.assertEqual(self.client.get(self.path).data["data"], {"points": 0, "item_keys": []})

    def test_buying_takes_points_and_gives_the_item(self):
        price = catalog.items()[PAID_TOP]["price"]
        give_points(self.user, price + 5)
        response = self.buy(PAID_TOP)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["data"], {"item_key": PAID_TOP, "points": 5})
        self.assertEqual(self.client.get(self.path).data["data"], {"points": 5, "item_keys": [PAID_TOP]})

    def test_exact_price_is_enough_and_one_less_is_not(self):
        price = catalog.items()[PAID_TOP]["price"]
        give_points(self.user, price - 1)
        self.assert_error(self.buy(PAID_TOP), 409, "NOT_ENOUGH_POINTS")
        give_points(self.user, 1)
        self.assertEqual(self.buy(PAID_TOP).status_code, 201)

    def test_same_item_is_sold_once(self):
        give_points(self.user, 1000)
        self.buy(PAID_TOP)
        self.assert_error(self.buy(PAID_TOP), 409, "ALREADY_OWNED")
        self.assertEqual(PointTransaction.objects.filter(item_key=PAID_TOP).count(), 1)

    def test_granted_item_is_not_sold_again(self):
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, self.user.nickname)
        self.assert_error(self.buy(STARTER_TOP), 409, "ALREADY_OWNED")
        self.assert_error(self.buy(STARTER_LAPTOP), 409, "ALREADY_OWNED")

    def test_a_laptop_is_bought_like_clothes(self):
        price = catalog.items()[PAID_LAPTOP]["price"]
        give_points(self.user, price)
        self.assertEqual(self.buy(PAID_LAPTOP).data["data"], {"item_key": PAID_LAPTOP, "points": 0})
        self.assertEqual(self.client.get(self.path).data["data"]["item_keys"], [PAID_LAPTOP])

    def test_a_vehicle_is_bought_like_clothes(self):
        price = catalog.items()[VEHICLE]["price"]
        give_points(self.user, price)
        self.assertEqual(self.buy(VEHICLE).data["data"], {"item_key": VEHICLE, "points": 0})
        self.assertEqual(self.client.get(self.path).data["data"]["item_keys"], [VEHICLE])

    def test_the_starter_laptop_is_sold_to_an_account_without_it(self):
        give_points(self.user, catalog.items()[STARTER_LAPTOP]["price"])
        self.assertEqual(self.buy(STARTER_LAPTOP).status_code, 201)

    def test_unknown_item_is_refused(self):
        self.assert_error(self.buy("top/crown"), 400, "UNKNOWN_ITEM")

    def test_other_users_points_and_items_are_separate(self):
        other = make_user("other")
        give_points(other, 1000)
        services.buy_item(other.pk, PAID_TOP)
        self.assertEqual(self.client.get(self.path).data["data"], {"points": 0, "item_keys": []})


class PetTest(ApiCase):
    path = "/api/v1/me/pets"

    def setUp(self):
        super().setUp()
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)

    def buy(self, *item_keys, user=None):
        owner = user or self.user
        give_points(owner, 1000)
        for item_key in item_keys:
            services.buy_item(owner.pk, item_key)

    def mine(self):
        return self.client.get(self.path).data["data"]

    def rename(self, nickname, pet_key="puppy"):
        return self.client.patch(f"{self.path}/{pet_key}", {"nickname": nickname}, format="json")

    def walk(self, pet_key):
        return self.client.put("/api/v1/me/active-pet", {"pet_key": pet_key}, format="json")

    def test_new_user_has_no_pets(self):
        self.assertEqual(self.mine(), {"items": [], "active_pet_key": None})

    def test_buying_a_pet_gives_a_nameless_pet_that_stays_home(self):
        price = catalog.items()[PET]["price"]
        give_points(self.user, price)
        response = self.client.post("/api/v1/me/items", {"item_key": PET}, format="json")
        self.assertEqual((response.status_code, response.data["data"]), (201, {"item_key": PET, "points": 0}))
        self.assertEqual(self.mine(), {"items": [{"pet_key": "puppy", "nickname": None}], "active_pet_key": None})

    def test_pets_are_listed_in_the_order_they_came(self):
        self.buy(PET, OTHER_PET)
        self.assertEqual([pet["pet_key"] for pet in self.mine()["items"]], ["puppy", "chick"])

    def test_other_items_give_no_pet(self):
        self.buy(PAID_TOP, VEHICLE)
        self.assertFalse(Pet.objects.exists())

    def test_a_refused_purchase_gives_no_pet(self):
        give_points(self.user, catalog.items()[PET]["price"] - 1)
        self.assert_error(self.client.post("/api/v1/me/items", {"item_key": PET}, format="json"), 409, "NOT_ENOUGH_POINTS")
        self.assertFalse(Pet.objects.exists())
        self.buy(PET)
        self.assert_error(self.client.post("/api/v1/me/items", {"item_key": PET}, format="json"), 409, "ALREADY_OWNED")
        self.assertEqual(Pet.objects.count(), 1)

    def test_a_pet_that_cannot_be_saved_undoes_the_purchase(self):
        give_points(self.user, 1000)
        with mock.patch.object(services, "_add_pets", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            services.buy_item(self.user.pk, PET)
        self.assertEqual(selectors.get_my_items(self.user.pk), {"points": 1000, "item_keys": []})

    def test_a_pet_is_named_renamed_and_unnamed(self):
        self.buy(PET, OTHER_PET)
        for nickname in ("콩이", "보리", None):
            response = self.rename(nickname)
            self.assertEqual((response.status_code, response.data["data"]), (200, {"pet_key": "puppy", "nickname": nickname}))
            self.assertEqual(
                self.mine()["items"], [{"pet_key": "puppy", "nickname": nickname}, {"pet_key": "chick", "nickname": None}]
            )

    def test_spaces_around_a_name_are_cut_off(self):
        self.buy(PET)
        self.assertEqual(self.rename("  우리 콩이  ").data["data"]["nickname"], "우리 콩이")
        self.assertEqual(self.rename(f" {'가' * 30} ").data["data"]["nickname"], "가" * 30)

    def test_blank_long_and_missing_names_are_refused(self):
        self.buy(PET)
        self.rename("콩이")
        for nickname in ("", "   ", "가" * 31):
            with self.subTest(nickname=nickname):
                self.assert_error(self.rename(nickname), 400, "VALIDATION_ERROR")
        self.assert_error(self.client.patch(f"{self.path}/puppy", {}, format="json"), 400, "VALIDATION_ERROR")
        self.assertEqual(Pet.objects.get().nickname, "콩이")

    def test_two_pets_can_share_a_name(self):
        other = make_user("other")
        self.buy(PET, OTHER_PET)
        self.buy(PET, user=other)
        services.rename_pet(other.pk, "puppy", "콩이")
        self.assertEqual(self.rename("콩이").status_code, 200)
        self.assertEqual(self.rename("콩이", "chick").status_code, 200)

    def test_only_an_owned_pet_can_be_named(self):
        other = make_user("other")
        self.buy(PET, user=other)
        self.assert_error(self.rename("콩이"), 404, "NOT_FOUND")
        self.assert_error(self.rename("콩이", "retired_pet"), 404, "NOT_FOUND")
        self.assertIsNone(Pet.objects.get(user=other).nickname)

    def test_a_pet_is_taken_out_swapped_and_left_home(self):
        self.buy(PET, OTHER_PET)
        for pet_key in ("puppy", "chick", "chick", None, None):
            response = self.walk(pet_key)
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["data"]["active_pet_key"], pet_key)
            self.assertEqual(response.data["data"], self.mine())
        self.assertEqual(Pet.objects.count(), 2)

    def test_only_an_owned_pet_can_be_taken_out(self):
        self.buy(PET)
        self.buy(OTHER_PET, user=make_user("other"))
        self.walk("puppy")
        self.assert_error(self.walk("chick"), 409, "PET_NOT_OWNED")
        self.assert_error(self.walk("retired_pet"), 409, "PET_NOT_OWNED")
        self.assertEqual(self.mine()["active_pet_key"], "puppy")

    def test_bad_requests_are_refused(self):
        for body in ({}, {"pet_key": ""}, {"pet_key": "a" * 51}):
            with self.subTest(body=body):
                self.assert_error(self.client.put("/api/v1/me/active-pet", body, format="json"), 400, "VALIDATION_ERROR")

    def test_a_character_is_needed_to_take_a_pet_out(self):
        self.buy(PET)
        Character.objects.all().delete()
        for pet_key in ("puppy", None):
            self.assert_error(self.walk(pet_key), 409, "CHARACTER_REQUIRED")
        self.assertEqual(self.mine(), {"items": [{"pet_key": "puppy", "nickname": None}], "active_pet_key": None})

    def test_a_pet_no_longer_in_the_catalog_is_hidden_but_kept(self):
        self.buy(PET)
        gone = Pet.objects.create(user=self.user, pet_key="retired_pet")
        Character.objects.update(active_pet=gone)
        self.assertEqual(self.mine(), {"items": [{"pet_key": "puppy", "nickname": None}], "active_pet_key": None})
        self.assert_error(self.rename("콩이", "retired_pet"), 404, "NOT_FOUND")
        self.assert_error(self.walk("retired_pet"), 409, "PET_NOT_OWNED")
        self.assertEqual(Character.objects.get().active_pet, gone)
        self.assertEqual(self.walk("puppy").data["data"]["active_pet_key"], "puppy")
        self.assertTrue(Pet.objects.filter(pk=gone.pk).exists())

    def test_changing_clothes_keeps_the_pet(self):
        self.buy(PET, HAT)
        self.walk("puppy")
        PointTransaction.objects.bulk_create(
            PointTransaction(user=self.user, kind=PointTransaction.Kind.GRANT, amount=0, item_key=key) for key in STARTER_KEYS
        )
        services.save_character(self.user.pk, "base", SKIN, {**OUTFIT, "hat": "cap"})
        self.assertEqual(self.mine()["active_pet_key"], "puppy")


class DrinkOrderTest(ApiCase):
    path = "/api/v1/me/drink-orders"

    def order(self, drink_key=DRINK, **body):
        return self.client.post(self.path, {"drink_key": drink_key, **body}, format="json")

    def active(self):
        return self.client.get("/api/v1/me/active-drink").data["data"]

    def spans(self):
        return list(DrinkOrder.objects.order_by("created_at").values_list("effect_starts_at", "effect_ends_at"))

    def test_ordering_takes_points_and_leaves_a_record(self):
        price = catalog.drinks()[DRINK]["price"]
        give_points(self.user, price + 3)
        response = self.order()
        self.assertEqual(response.status_code, 201)
        order = DrinkOrder.objects.get(user=self.user)
        self.assertEqual(
            response.data["data"],
            {
                "id": str(order.pk),
                "drink_key": DRINK,
                "price": price,
                "points": 3,
                "active_drink": {"drink_key": DRINK, "until": timezone.localtime(order.effect_ends_at).isoformat()},
            },
        )
        self.assertEqual(order.drink_key, DRINK)
        self.assertEqual(order.point_transaction.amount, -price)
        self.assertEqual(order.point_transaction.kind, PointTransaction.Kind.ORDER)

    def test_same_drink_can_be_ordered_again(self):
        price = catalog.drinks()[DRINK]["price"]
        give_points(self.user, price * 2)
        self.assertEqual(self.order().status_code, 201)
        self.assertEqual(self.order().data["data"]["points"], 0)
        self.assertEqual(DrinkOrder.objects.filter(user=self.user, drink_key=DRINK).count(), 2)

    def test_exact_price_is_enough_and_one_less_is_not(self):
        price = catalog.drinks()[DRINK]["price"]
        give_points(self.user, price - 1)
        self.assert_error(self.order(), 409, "NOT_ENOUGH_POINTS")
        self.assertEqual(DrinkOrder.objects.count(), 0)
        give_points(self.user, 1)
        self.assertEqual(self.order().status_code, 201)

    def test_a_drink_works_from_now_for_its_minutes(self):
        give_points(self.user, 1000)
        before = timezone.now()
        self.order()
        [(start, end)] = self.spans()
        self.assertTrue(before <= start <= timezone.now())
        self.assertEqual(end - start, timedelta(minutes=catalog.drinks()[DRINK]["minutes"]))

    def test_the_same_drink_lines_up_without_a_limit(self):
        give_points(self.user, 1000)
        for _ in range(10):
            self.assertEqual(self.order().status_code, 201)
        spans = self.spans()
        self.assertEqual([end for _, end in spans[:-1]], [start for start, _ in spans[1:]])
        self.assertEqual(self.active(), {"drink_key": DRINK, "until": timezone.localtime(spans[-1][1]).isoformat()})

    def test_a_finished_drink_does_not_push_the_next_one(self):
        give_points(self.user, 1000)
        self.order()
        past = timezone.now() - timedelta(hours=1)
        DrinkOrder.objects.update(effect_starts_at=past, effect_ends_at=past + timedelta(minutes=30))
        before = timezone.now()
        self.assertEqual(self.order(OTHER_DRINK).status_code, 201)
        self.assertGreaterEqual(self.spans()[1][0], before)

    def test_another_drink_is_refused_until_the_replacement_is_confirmed(self):
        give_points(self.user, 1000)
        first = self.order().data["data"]
        self.assert_error(self.order(OTHER_DRINK), 409, "OTHER_DRINK_ACTIVE")
        self.assert_error(self.order(OTHER_DRINK, replaces_until=None), 409, "OTHER_DRINK_ACTIVE")
        self.assertEqual(self.active(), first["active_drink"])
        self.assertEqual(DrinkOrder.objects.count(), 1)
        self.assertEqual(selectors.get_point_balance(self.user.pk), first["points"])

    def test_a_confirmed_replacement_ends_every_waiting_order_now(self):
        give_points(self.user, 1000)
        for _ in range(3):
            until = self.order().data["data"]["active_drink"]["until"]
        response = self.order(OTHER_DRINK, replaces_until=until)
        self.assertEqual(response.status_code, 201)
        *old, (start, end) = self.spans()
        self.assertTrue(all(old_end == start for _, old_end in old))
        self.assertTrue(all(old_start <= old_end for old_start, old_end in old))
        self.assertEqual(end - start, timedelta(minutes=catalog.drinks()[OTHER_DRINK]["minutes"]))
        self.assertEqual(self.active(), {"drink_key": OTHER_DRINK, "until": timezone.localtime(end).isoformat()})

    def test_a_replacement_confirmed_before_the_time_grew_is_refused(self):
        give_points(self.user, 1000)
        seen = self.order().data["data"]["active_drink"]["until"]
        grown = self.order().data["data"]["active_drink"]
        self.assert_error(self.order(OTHER_DRINK, replaces_until=seen), 409, "OTHER_DRINK_ACTIVE")
        self.assertEqual(self.active(), grown)

    def test_a_replacement_goes_through_when_the_old_drink_already_ended(self):
        give_points(self.user, 1000)
        until = self.order().data["data"]["active_drink"]["until"]
        past = timezone.now() - timedelta(minutes=1)
        DrinkOrder.objects.update(effect_starts_at=past - timedelta(minutes=30), effect_ends_at=past)
        self.assertEqual(self.order(OTHER_DRINK, replaces_until=until).status_code, 201)
        self.assertEqual(self.spans()[0][1], past)

    def test_a_replacement_without_enough_points_keeps_the_old_drink(self):
        give_points(self.user, catalog.drinks()[DRINK]["price"])
        active = self.order().data["data"]["active_drink"]
        self.assert_error(self.order(OTHER_DRINK, replaces_until=active["until"]), 409, "NOT_ENOUGH_POINTS")
        self.assertEqual(self.active(), active)

    def test_finished_old_and_unlisted_orders_give_no_drink(self):
        now = timezone.now()
        DrinkOrder.objects.create(user=self.user, drink_key=DRINK)
        DrinkOrder.objects.create(
            user=self.user, drink_key=DRINK, effect_starts_at=now - timedelta(minutes=31), effect_ends_at=now - timedelta(minutes=1)
        )
        DrinkOrder.objects.create(
            user=self.user, drink_key="soju", effect_starts_at=now, effect_ends_at=now + timedelta(minutes=30)
        )
        self.assertEqual(self.active(), {"drink_key": None, "until": None})

    def test_unknown_drink_is_refused(self):
        give_points(self.user, 1000)
        self.assert_error(self.order("soju"), 400, "UNKNOWN_DRINK")

    def test_missing_drink_key_is_refused(self):
        self.assertEqual(self.client.post(self.path, {}, format="json").status_code, 400)

    def test_a_drink_is_not_an_owned_item(self):
        give_points(self.user, 1000)
        self.order()
        self.assertEqual(self.client.get("/api/v1/me/items").data["data"]["item_keys"], [])

    def test_other_users_points_are_separate(self):
        other = make_user("other")
        give_points(other, 1000)
        services.order_drink(other.pk, DRINK)
        self.assert_error(self.order(), 409, "NOT_ENOUGH_POINTS")


POINT, TICKET = GachaPull.PaidWith.values
EVENT = {"event_key": "party", "name": "잔치", "ticket_count": 200}
PARTY_TIME = datetime(2026, 12, 23, 3, tzinfo=UTC)


def held(*events):
    return mock.patch.dict(catalog.gacha(), {"events": list(events)})


def at(moment):
    return mock.patch.object(timezone, "now", return_value=moment)


def give_tickets(user, count, key="gift"):
    return GachaTicketGrant.objects.create(
        user=user, kind=GachaTicketGrant.Kind.EVENT, grant_key=key, ticket_count=count, remaining=count
    )


def rolled(grade, item_key):
    return mock.patch.object(services, "_roll", return_value=(grade, item_key))


class GachaTest(ApiCase):
    path = "/api/v1/me/gacha"
    price = catalog.gacha()["draw_price"]

    def setUp(self):
        super().setUp()
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)

    def pull(self, draw_count=1, pull_id=None, paid_with=POINT):
        body = {"id": str(pull_id or uuid.uuid4()), "draw_count": draw_count, "paid_with": paid_with}
        return self.client.post(f"{self.path}/pulls", body, format="json")

    def tickets(self):
        return self.client.get(self.path).data["data"]["tickets"]

    def blank_percent(self, *item_keys):
        total = 0
        for each in catalog.gacha()["grades"]:
            pool = catalog.gacha_pool("base", each["grade"])
            total += each["percent"] * len(set(item_keys) & set(pool)) / len(pool)
        return round(total, 1)

    def mine(self):
        return self.client.get("/api/v1/me/items").data["data"]

    def test_one_draw_takes_points_and_gives_the_item(self):
        give_points(self.user, self.price + 3)
        pull_id = uuid.uuid4()
        with rolled("LEGENDARY", VEHICLE):
            response = self.pull(pull_id=pull_id)
        self.assertEqual(response.status_code, 201)
        won = {"item_key": VEHICLE, "grade": "LEGENDARY", "is_duplicate": False}
        self.assertEqual(
            response.data["data"], {"id": str(pull_id), "draws": [won], "points": 3, "tickets": 0, "duplicate_percent": self.blank_percent(VEHICLE)}
        )
        self.assertEqual(self.mine(), {"points": 3, "item_keys": [VEHICLE]})
        paid = GachaPull.objects.get(pk=pull_id).point_transaction
        self.assertEqual((paid.kind, paid.amount), (PointTransaction.Kind.GACHA, -self.price))

    def test_ten_draws_are_paid_once_and_kept_in_order(self):
        give_points(self.user, self.price * 10)
        pull_id = uuid.uuid4()
        response = self.pull(10, pull_id)
        draws = response.data["data"]["draws"]
        self.assertEqual((len(draws), response.data["data"]["points"]), (10, 0))
        kept = GachaDraw.objects.filter(pull_id=pull_id).order_by("position")
        self.assertEqual([draw.position for draw in kept], list(range(10)))
        self.assertEqual([draw.item_key for draw in kept], [draw["item_key"] for draw in draws])
        new = [draw["item_key"] for draw in draws if not draw["is_duplicate"]]
        self.assertEqual(sorted(self.mine()["item_keys"]), sorted(new))

    def test_the_same_item_twice_in_ten_is_given_once(self):
        give_points(self.user, self.price * 10)
        with rolled("COMMON", PAID_TOP):
            draws = self.pull(10).data["data"]["draws"]
        self.assertEqual([draw["is_duplicate"] for draw in draws], [False] + [True] * 9)
        self.assertEqual(self.mine()["item_keys"], [PAID_TOP])

    def test_an_owned_item_is_a_blank(self):
        give_points(self.user, catalog.items()[PAID_TOP]["price"] + self.price)
        services.buy_item(self.user.pk, PAID_TOP)
        with rolled("COMMON", PAID_TOP):
            draws = self.pull().data["data"]["draws"]
        self.assertTrue(draws[0]["is_duplicate"])
        self.assertEqual(self.mine(), {"points": 0, "item_keys": [PAID_TOP]})

    def test_a_won_pet_moves_in_once(self):
        give_points(self.user, self.price * 11)
        with rolled("EPIC", PET):
            draws = self.pull(10).data["data"]["draws"]
            self.assertTrue(self.pull().data["data"]["draws"][0]["is_duplicate"])
        self.assertEqual([draw["is_duplicate"] for draw in draws], [False] + [True] * 9)
        self.assertEqual(list(Pet.objects.values_list("user_id", "pet_key", "nickname")), [(self.user.pk, "puppy", None)])

    def test_a_blank_leaves_the_bought_pet_alone(self):
        give_points(self.user, catalog.items()[PET]["price"] + self.price)
        services.buy_item(self.user.pk, PET)
        services.rename_pet(self.user.pk, "puppy", "콩이")
        with rolled("EPIC", PET):
            self.assertTrue(self.pull().data["data"]["draws"][0]["is_duplicate"])
        self.assertEqual(Pet.objects.get().nickname, "콩이")

    def test_pets_and_clothes_won_together_are_told_apart(self):
        give_points(self.user, self.price * 10)
        rolls = [("EPIC", PET), ("COMMON", PAID_TOP), ("RARE", OTHER_PET), *[("LEGENDARY", VEHICLE)] * 7]
        with mock.patch.object(services, "_roll", side_effect=rolls):
            self.pull(10)
        self.assertCountEqual(self.mine()["item_keys"], [PET, PAID_TOP, OTHER_PET, VEHICLE])
        self.assertCountEqual(Pet.objects.values_list("pet_key", flat=True), ["puppy", "chick"])

    def test_exact_price_is_enough_and_one_less_is_not(self):
        for draw_count in (1, 10):
            with self.subTest(draw_count=draw_count):
                give_points(self.user, self.price * draw_count - 1)
                pull_id = uuid.uuid4()
                self.assert_error(self.pull(draw_count, pull_id), 409, "NOT_ENOUGH_POINTS")
                self.assertFalse(GachaPull.objects.filter(pk=pull_id).exists())
                give_points(self.user, 1)
                self.assertEqual(self.pull(draw_count, pull_id).data["data"]["points"], 0)

    def test_the_blank_chance_follows_what_is_owned(self):
        percent = lambda: self.client.get(self.path).data["data"]["duplicate_percent"]
        self.assertEqual(percent(), 0)
        for each in catalog.gacha()["grades"]:
            for item_key in catalog.gacha_pool("base", each["grade"]):
                PointTransaction.objects.create(
                    user=self.user, kind=PointTransaction.Kind.PRIZE, amount=0, item_key=item_key
                )
            if each["grade"] == "COMMON":
                self.assertEqual(percent(), each["percent"])
        self.assertEqual(percent(), 100)

    def test_a_failure_in_the_middle_leaves_nothing(self):
        give_points(self.user, self.price * 10)
        rolls = [("EPIC", PET)] * 6 + [RuntimeError]
        with mock.patch.object(services, "_roll", side_effect=rolls), self.assertRaises(RuntimeError):
            services.pull_gacha(self.user.pk, uuid.uuid4(), 10, POINT)
        self.assertEqual((GachaPull.objects.count(), GachaDraw.objects.count(), Pet.objects.count()), (0, 0, 0))
        self.assertEqual(self.mine(), {"points": self.price * 10, "item_keys": []})

    def test_pulling_again_with_the_same_id_returns_the_first_result(self):
        give_points(self.user, self.price * 20)
        pull_id = uuid.uuid4()
        first = self.pull(10, pull_id)
        with rolled("LEGENDARY", VEHICLE):
            second = self.pull(10, pull_id)
        self.assertEqual(first.data["data"], second.data["data"])
        self.assertEqual(second.data["data"]["points"], self.price * 10)

    def test_an_id_used_for_another_pull_is_refused(self):
        give_points(self.user, 1000)
        other = make_user("other")
        give_points(other, 1000)
        Character.objects.create(user=other, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        theirs, mine = uuid.uuid4(), uuid.uuid4()
        services.pull_gacha(other.pk, theirs, 1, POINT)
        self.assert_error(self.pull(1, theirs), 409, "PULL_ID_TAKEN")
        self.pull(1, mine)
        self.assert_error(self.pull(10, mine), 409, "PULL_ID_TAKEN")
        give_tickets(self.user, 5)
        self.assert_error(self.pull(1, mine, TICKET), 409, "PULL_ID_TAKEN")
        self.assertEqual((selectors.get_point_balance(self.user.pk), self.tickets()), (1000 - self.price, 5))

    def test_a_ticket_pull_leaves_the_points(self):
        give_points(self.user, self.price)
        give_tickets(self.user, 11)
        for draw_count, left in ((10, 1), (1, 0)):
            result = self.pull(draw_count, paid_with=TICKET).data["data"]
            self.assertEqual((len(result["draws"]), result["tickets"], result["points"]), (draw_count, left, self.price))
        self.assertFalse(PointTransaction.objects.filter(kind=PointTransaction.Kind.GACHA).exists())

    def test_a_point_pull_leaves_the_tickets(self):
        give_points(self.user, self.price)
        give_tickets(self.user, 3)
        self.assertEqual(self.pull().data["data"]["tickets"], 3)

    def test_missing_tickets_are_not_paid_with_points(self):
        give_points(self.user, self.price * 10)
        give_tickets(self.user, 9)
        self.assert_error(self.pull(10, paid_with=TICKET), 409, "NOT_ENOUGH_TICKETS")
        self.assertEqual((self.tickets(), self.mine()["points"]), (9, self.price * 10))
        self.assertEqual(GachaPull.objects.count(), 0)

    def test_ten_tickets_come_from_the_oldest_bundles(self):
        for key, count in (("first", 3), ("second", 4), ("third", 200)):
            give_tickets(self.user, count, key)
            GachaTicketGrant.objects.filter(grant_key=key).update(created_at=PARTY_TIME + timedelta(hours=count))
        self.assertEqual(self.pull(10, paid_with=TICKET).data["data"]["tickets"], 197)
        left = dict(GachaTicketGrant.objects.values_list("grant_key", "remaining"))
        self.assertEqual(left, {"first": 0, "second": 0, "third": 197})

    def test_the_same_ticket_pull_spends_once(self):
        give_tickets(self.user, 20)
        pull_id = uuid.uuid4()
        first = self.pull(10, pull_id, TICKET)
        self.assertEqual(self.pull(10, pull_id, TICKET).data["data"], first.data["data"])
        self.assertEqual(self.tickets(), 10)

    def test_a_failure_in_the_middle_gives_the_tickets_back(self):
        give_tickets(self.user, 10)
        rolls = [("COMMON", PAID_TOP)] * 6 + [RuntimeError]
        with mock.patch.object(services, "_roll", side_effect=rolls), self.assertRaises(RuntimeError):
            services.pull_gacha(self.user.pk, uuid.uuid4(), 10, TICKET)
        self.assertEqual((self.tickets(), GachaPull.objects.count()), (10, 0))

    def test_two_hundred_tickets_make_twenty_pulls_of_ten(self):
        give_tickets(self.user, 200)
        for turn in range(20):
            self.assertEqual(self.pull(10, paid_with=TICKET).data["data"]["tickets"], 190 - turn * 10)
        self.assert_error(self.pull(paid_with=TICKET), 409, "NOT_ENOUGH_TICKETS")
        self.assertEqual(GachaDraw.objects.count(), 200)

    def test_bad_requests_are_refused(self):
        give_points(self.user, 10000)
        give_tickets(self.user, 100)
        for body in (
            {"id": "pull", "draw_count": 1, "paid_with": POINT},
            {"id": str(uuid.uuid4()), "paid_with": POINT},
            {"id": str(uuid.uuid4()), "draw_count": 0, "paid_with": POINT},
            {"id": str(uuid.uuid4()), "draw_count": 2, "paid_with": TICKET},
            {"id": str(uuid.uuid4()), "draw_count": 1},
            {"id": str(uuid.uuid4()), "draw_count": 1, "paid_with": "FREE"},
        ):
            with self.subTest(body=body):
                self.assert_error(
                    self.client.post(f"{self.path}/pulls", body, format="json"), 400, "VALIDATION_ERROR"
                )
        self.assertEqual(GachaPull.objects.count(), 0)

    def test_a_character_is_needed(self):
        Character.objects.all().delete()
        self.assertIsNone(self.client.get(self.path).data["data"]["duplicate_percent"])
        give_tickets(self.user, 1)
        self.assert_error(self.pull(paid_with=TICKET), 409, "CHARACTER_REQUIRED")
        self.assertEqual(self.tickets(), 1)

    def test_a_won_item_can_be_worn(self):
        Character.objects.all().delete()
        services.save_character(self.user.pk, "base", SKIN, OUTFIT, self.user.nickname)
        give_tickets(self.user, 1)
        with rolled("LEGENDARY", VEHICLE):
            self.pull(paid_with=TICKET)
        saved = services.save_character(self.user.pk, "base", SKIN, {**OUTFIT, "vehicle": "kart"})
        self.assertEqual(saved.outfit["vehicle"], "kart")

    def test_a_roll_follows_the_grade_and_the_avatar(self):
        for grade in GachaGrade.values:
            with mock.patch.object(services.DICE, "choices", return_value=[grade]) as choices:
                found, item_key = services._roll("base_female")
            self.assertEqual(choices.call_args.kwargs["weights"], [each["percent"] for each in catalog.gacha()["grades"]])
            self.assertEqual(found, grade)
            self.assertEqual(catalog.items()[item_key]["grade"], grade)
            self.assertIn("base_female", catalog.items()[item_key]["avatar_keys"])


class GachaTicketGrantTest(ApiCase):
    daily = {"kind": "DAILY", "name": "오늘의 티켓", "ticket_count": catalog.gacha()["daily_ticket_count"]}
    party = {"kind": "EVENT", "name": "잔치", "ticket_count": 200}

    def setUp(self):
        super().setUp()
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)

    def enter(self):
        response = self.client.post("/api/v1/realtime/tickets")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["data"]["ticket"])
        return response.data["data"]["gacha_tickets"]

    def tickets(self):
        return selectors.get_ticket_count(self.user.pk)

    def test_entering_gives_the_daily_and_the_event_tickets_once(self):
        with held(EVENT), at(PARTY_TIME):
            self.assertEqual(self.enter(), [self.daily, self.party])
            self.assertEqual(self.enter(), [])
        self.assertEqual(self.tickets(), 200 + self.daily["ticket_count"])

    def test_the_daily_ticket_comes_back_at_midnight_in_korea_and_piles_up(self):
        before = datetime(2026, 12, 22, 14, 59, 59, tzinfo=UTC)
        with held():
            for moment, given in ((before, [self.daily]), (before, []), (before + timedelta(seconds=1), [self.daily])):
                with at(moment):
                    self.assertEqual(self.enter(), given)
        keys = GachaTicketGrant.objects.order_by("grant_key").values_list("grant_key", flat=True)
        self.assertEqual(list(keys), ["2026-12-22", "2026-12-23"])
        self.assertEqual(self.tickets(), self.daily["ticket_count"] * 2)

    def test_an_event_is_given_once_however_late_the_user_returns(self):
        for days, given in ((0, [self.daily, self.party]), (1, [self.daily]), (400, [self.daily])):
            with held(EVENT), at(PARTY_TIME + timedelta(days=days)):
                self.assertEqual(self.enter(), given)

    def test_an_event_added_later_is_given_on_the_next_entry(self):
        with at(PARTY_TIME):
            with held():
                self.assertEqual(self.enter(), [self.daily])
            with held(EVENT):
                self.assertEqual(self.enter(), [self.party])

    def test_event_tickets_stay_after_the_event(self):
        with held(EVENT), at(PARTY_TIME):
            self.enter()
        with held(), at(PARTY_TIME + timedelta(days=300)):
            services.pull_gacha(self.user.pk, uuid.uuid4(), 10, TICKET)
        self.assertEqual(self.tickets(), 190 + self.daily["ticket_count"])

    def test_two_events_are_given_apart(self):
        with held(EVENT, {**EVENT, "event_key": "encore", "ticket_count": 5}), at(PARTY_TIME):
            self.assertEqual([grant["ticket_count"] for grant in self.enter()], [self.daily["ticket_count"], 200, 5])

    def test_a_broken_event_does_not_stop_the_entry(self):
        with held({"event_key": "broken"}), self.assertLogs("metaverse.services", "ERROR"):
            self.assertEqual(self.enter(), [])
        with held(EVENT), at(PARTY_TIME):
            self.assertEqual(self.enter(), [self.daily, self.party])

    def test_what_is_left_matches_what_was_given_and_drawn(self):
        with held(EVENT), at(PARTY_TIME):
            self.enter()
        for draw_count in (10, 1, 10):
            services.pull_gacha(self.user.pk, uuid.uuid4(), draw_count, TICKET)
        given = sum(GachaTicketGrant.objects.values_list("ticket_count", flat=True))
        drawn = sum(GachaPull.objects.filter(paid_with=TICKET).values_list("draw_count", flat=True))
        self.assertEqual(self.tickets(), given - drawn)


class RaceTest(TransactionTestCase):
    def race(self, *jobs):
        gate = threading.Barrier(len(jobs))
        results = []

        def run(job):
            try:
                gate.wait()
                job()
                results.append("OK")
            except ApiError as error:
                results.append(error.error_code)
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return sorted(results)

    def test_points_are_not_spent_twice(self):
        user = make_user()
        price = catalog.items()[OTHER_TOP]["price"]
        give_points(user, price)
        results = self.race(
            lambda: services.buy_item(user.pk, PAID_TOP),
            lambda: services.buy_item(user.pk, OTHER_TOP),
        )
        self.assertEqual(results, ["NOT_ENOUGH_POINTS", "OK"])
        self.assertGreaterEqual(selectors.get_point_balance(user.pk), 0)

    def test_drinks_ordered_at_once_do_not_overdraw(self):
        user = make_user()
        give_points(user, catalog.drinks()[DRINK]["price"] * 2)
        results = self.race(*[lambda: services.order_drink(user.pk, DRINK)] * 4)
        self.assertEqual(results, ["NOT_ENOUGH_POINTS"] * 2 + ["OK"] * 2)
        self.assertEqual(selectors.get_point_balance(user.pk), 0)

    def test_drinks_ordered_at_once_still_line_up(self):
        user = make_user()
        give_points(user, 1000)
        self.assertEqual(self.race(*[lambda: services.order_drink(user.pk, DRINK)] * 4), ["OK"] * 4)
        spans = list(DrinkOrder.objects.order_by("effect_starts_at").values_list("effect_starts_at", "effect_ends_at"))
        self.assertEqual([end for _, end in spans[:-1]], [start for start, _ in spans[1:]])

    def test_two_replacements_at_once_leave_one_drink(self):
        user = make_user()
        give_points(user, 1000)
        services.order_drink(user.pk, DRINK)
        until = DrinkOrder.objects.get().effect_ends_at
        keys = ("ice_americano", OTHER_DRINK)
        results = self.race(*[lambda key=key: services.order_drink(user.pk, key, until) for key in keys])
        self.assertEqual(sorted(results), ["OK", "OTHER_DRINK_ACTIVE"])
        self.assertEqual(DrinkOrder.objects.filter(effect_ends_at__gt=timezone.now()).count(), 1)

    def test_same_item_bought_at_once_is_sold_once(self):
        user = make_user()
        give_points(user, 1000)
        results = self.race(*[lambda: services.buy_item(user.pk, PAID_TOP)] * 4)
        self.assertEqual(results, ["ALREADY_OWNED"] * 3 + ["OK"])

    def test_same_pet_bought_at_once_is_one_pet(self):
        user = make_user()
        give_points(user, catalog.items()[PET]["price"] * 4)
        results = self.race(*[lambda: services.buy_item(user.pk, PET)] * 4)
        self.assertEqual(results, ["ALREADY_OWNED"] * 3 + ["OK"])
        self.assertEqual(Pet.objects.filter(user=user, pet_key="puppy").count(), 1)

    def test_same_pet_bought_and_won_at_once_is_one_pet(self):
        user = self.make_drawer(points=1000)
        with rolled("EPIC", PET):
            results = self.race(
                lambda: services.buy_item(user.pk, PET),
                *[lambda: services.pull_gacha(user.pk, uuid.uuid4(), 1, POINT)] * 3,
            )
        self.assertIn(results, (["OK"] * 4, ["ALREADY_OWNED"] + ["OK"] * 3))
        self.assertEqual(Pet.objects.filter(user=user, pet_key="puppy").count(), 1)

    def make_drawer(self, login_id="drawer", points=0):
        user = make_user(login_id)
        Character.objects.create(user=user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        if points:
            give_points(user, points)
        return user

    def test_entries_at_once_are_given_tickets_once(self):
        user = self.make_drawer()
        told = []
        with held(EVENT), at(PARTY_TIME):
            results = self.race(*[lambda: told.extend(services.grant_gacha_tickets(user.pk))] * 4)
        self.assertEqual(results, ["OK"] * 4)
        self.assertEqual(sorted(each["kind"] for each in told), ["DAILY", "EVENT"])
        self.assertEqual(GachaTicketGrant.objects.count(), 2)

    def test_tickets_spent_at_once_do_not_overdraw(self):
        user = self.make_drawer()
        give_tickets(user, 13, "first")
        give_tickets(user, 9, "second")
        results = self.race(*[lambda: services.pull_gacha(user.pk, uuid.uuid4(), 10, TICKET)] * 4)
        self.assertEqual(results, ["NOT_ENOUGH_TICKETS"] * 2 + ["OK"] * 2)
        self.assertEqual((selectors.get_ticket_count(user.pk), GachaDraw.objects.count()), (2, 20))

    def test_one_pull_sent_at_once_is_paid_and_drawn_once(self):
        price = catalog.gacha()["draw_price"]
        user = self.make_drawer(points=price * 20)
        pull_id = uuid.uuid4()
        seen = []

        def job():
            seen.append([draw.item_key for draw in services.pull_gacha(user.pk, pull_id, 10, POINT)["draws"]])

        self.assertEqual(self.race(*[job] * 4), ["OK"] * 4)
        self.assertEqual(seen, seen[:1] * 4)
        self.assertEqual(selectors.get_point_balance(user.pk), price * 10)
        self.assertEqual(GachaDraw.objects.count(), 10)

    def test_pulls_sent_at_once_do_not_overdraw(self):
        user = self.make_drawer(points=catalog.gacha()["draw_price"] * 20)
        results = self.race(*[lambda: services.pull_gacha(user.pk, uuid.uuid4(), 10, POINT)] * 4)
        self.assertEqual(results, ["NOT_ENOUGH_POINTS"] * 2 + ["OK"] * 2)
        self.assertEqual(selectors.get_point_balance(user.pk), 0)

    def test_one_id_used_by_two_users_goes_to_one(self):
        users = [self.make_drawer("first", 1000), self.make_drawer("second", 1000)]
        pull_id = uuid.uuid4()
        results = self.race(*[lambda user=user: services.pull_gacha(user.pk, pull_id, 1, POINT) for user in users])
        self.assertEqual(results, ["OK", "PULL_ID_TAKEN"])
        price = catalog.gacha()["draw_price"]
        self.assertEqual(sorted(selectors.get_point_balance(user.pk) for user in users), [1000 - price, 1000])

    def test_two_pulls_with_the_same_prize_give_it_once(self):
        user = self.make_drawer(points=1000)
        with rolled("COMMON", PAID_TOP):
            results = self.race(*[lambda: services.pull_gacha(user.pk, uuid.uuid4(), 1, POINT)] * 2)
        self.assertEqual(results, ["OK", "OK"])
        self.assertEqual(GachaDraw.objects.filter(is_duplicate=True).count(), 1)
        self.assertEqual(selectors.get_owned_item_keys(user.pk), [PAID_TOP])

    def test_study_ended_at_once_pays_once(self):
        user = make_user()
        Profile.objects.create(user=user, participation_status="SEEKING")
        session = services.start_study(user.pk)
        StudySession.objects.filter(pk=session.pk).update(started_at=timezone.now() - timedelta(minutes=7, seconds=1))
        results = self.race(*[lambda: services.end_study(user.pk, session.pk)] * 4)
        self.assertEqual(results, ["OK"] + ["STUDY_ALREADY_ENDED"] * 3)
        self.assertEqual(selectors.get_point_balance(user.pk), 7)
        self.assertEqual(Profile.objects.get(user=user).study_minutes, 7)

    def test_avatar_made_at_once_is_granted_once(self):
        user = make_user()
        results = self.race(*[lambda: services.save_character(user.pk, "base", SKIN, OUTFIT, "새 이름")] * 4)
        self.assertEqual(results, ["NICKNAME_LOCKED"] * 3 + ["OK"])
        self.assertEqual(selectors.get_point_balance(user.pk), 60)

    def test_guides_closed_at_once_are_all_taken_off(self):
        user = make_user()
        services.save_character(user.pk, "base", SKIN, OUTFIT, "새 이름")
        results = self.race(*[lambda key=key: services.finish_guide(user.pk, key) for key in ("MOVE", "BOARD", "STUDY")])
        self.assertEqual(results, ["OK"] * 3)
        self.assertEqual(Character.objects.get(user=user).pending_guides, [])

    def test_one_nickname_goes_to_one_user(self):
        users = [make_user("first"), make_user("second")]
        results = self.race(
            *[lambda user=user: services.save_character(user.pk, "base", SKIN, OUTFIT, "같은 이름") for user in users]
        )
        self.assertEqual(results, ["NICKNAME_TAKEN", "OK"])

    def test_nickname_changed_at_once_stops_at_the_limit(self):
        user = make_user()
        account_services.use_nickname_change(user.pk, "하나")
        results = self.race(
            *[lambda name=name: account_services.use_nickname_change(user.pk, name) for name in ("둘", "셋", "넷", "다섯")]
        )
        self.assertEqual(results, ["NICKNAME_CHANGES_USED_UP"] * 3 + ["OK"])
        user.refresh_from_db()
        self.assertEqual(user.nickname_change_count, 2)

    def test_two_users_changing_to_one_nickname_spend_one_change(self):
        users = [make_user("first"), make_user("second")]
        results = self.race(
            *[lambda user=user: account_services.use_nickname_change(user.pk, "같은 이름") for user in users]
        )
        self.assertEqual(results, ["NICKNAME_TAKEN", "OK"])
        for user in users:
            user.refresh_from_db()
        self.assertEqual(sorted(user.nickname_change_count for user in users), [0, 1])

    def test_only_one_session_stays_open(self):
        user = make_user()
        self.race(*[lambda: services.start_study(user.pk)] * 4)
        self.assertEqual(StudySession.objects.filter(ended_at__isnull=True, discarded_at__isnull=True).count(), 1)


class RealtimeTicketTest(ApiCase):
    path = "/api/v1/realtime/tickets"

    def claims(self):
        response = self.client.post(self.path)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["data"]["expires_in"], 60)
        return jwt.decode(response.data["data"]["ticket"], settings.REALTIME_TICKET_SECRET, algorithms=["HS256"])

    def test_needs_a_character(self):
        self.assert_error(self.client.post(self.path), 409, "CHARACTER_REQUIRED")

    def test_carries_the_user_and_no_position_at_first(self):
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        claims = self.claims()
        self.assertEqual(claims["sub"], str(self.user.pk))
        self.assertEqual(claims["nickname"], self.user.nickname)
        self.assertEqual(claims["avatar_key"], "base")
        self.assertEqual((claims["skin_color"], claims["outfit"]), (SKIN, SAVED_OUTFIT))
        self.assertIsNone(claims["position"])
        self.assertEqual(claims["exp"] - claims["iat"], 60)

    def test_carries_the_vehicle_and_its_color(self):
        outfit = {**OUTFIT, "vehicle": "kart", "vehicle_color": "#ffd67a"}
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=outfit)
        self.assertEqual((self.claims()["outfit"]["vehicle"], self.claims()["outfit"]["vehicle_color"]), ("kart", "#ffd67a"))

    def test_carries_the_active_drink(self):
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        self.assertEqual(self.claims()["active_drink"], {"drink_key": None, "until": None})
        give_points(self.user, 1000)
        active = services.order_drink(self.user.pk, OTHER_DRINK)["active_drink"]
        self.assertEqual(self.claims()["active_drink"], active)

    def test_carries_the_pet_taken_out(self):
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, PET)
        self.assertIsNone(self.claims()["pet"])
        services.save_active_pet(self.user.pk, "puppy")
        self.assertEqual(self.claims()["pet"], {"pet_key": "puppy", "nickname": None})
        services.rename_pet(self.user.pk, "puppy", "콩이")
        self.assertEqual(self.claims()["pet"], {"pet_key": "puppy", "nickname": "콩이"})
        self.assertNotIn("pet", self.claims()["outfit"])
        services.save_active_pet(self.user.pk, None)
        self.assertIsNone(self.claims()["pet"])

    def test_a_pet_no_longer_in_the_catalog_does_not_stop_the_entry(self):
        gone = Pet.objects.create(user=self.user, pet_key="retired_pet", nickname="용용이")
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT, active_pet=gone)
        self.assertIsNone(self.claims()["pet"])

    def test_carries_the_saved_position(self):
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        saved = {"map_key": "cafe", "x": 440.0, "y": 224.0, "direction": "NW"}
        CharacterPosition.objects.create(user=self.user, **saved)
        self.assertEqual(self.claims()["position"], saved)


class InternalCase(APITestCase):
    def setUp(self):
        self.user = make_user()
        self.client = APIClient()
        self.client.credentials(HTTP_X_INTERNAL_KEY=settings.INTERNAL_API_KEY)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.data)
        self.assertEqual(response.data["error"]["code"], code)


class InternalKeyTest(InternalCase):
    def test_refuses_a_missing_or_wrong_key(self):
        for key in ("", "wrong", "틀린 키"):
            self.client.credentials(HTTP_X_INTERNAL_KEY=key)
            for method, path in [
                ("put", "/internal/v1/positions"),
                ("get", f"/internal/v1/characters/{uuid.uuid4()}"),
                ("post", "/internal/v1/chat-messages"),
                ("post", "/internal/v1/study-sessions"),
                ("patch", f"/internal/v1/study-sessions/{uuid.uuid4()}"),
            ]:
                response = getattr(self.client, method)(path, {}, format="json")
                self.assert_error(response, 401, "INTERNAL_AUTH_FAILED")

    def test_a_logged_in_user_without_the_key_is_refused(self):
        self.client.credentials()
        self.client.force_authenticate(user=self.user)
        response = self.client.post("/internal/v1/study-sessions", {"user_id": str(self.user.pk)}, format="json")
        self.assert_error(response, 401, "INTERNAL_AUTH_FAILED")


class StudyCase(InternalCase):
    path = "/internal/v1/study-sessions"

    def start(self, user_id):
        return self.client.post(self.path, {"user_id": str(user_id)}, format="json")

    def end(self, session_id):
        return self.client.patch(f"{self.path}/{session_id}", {"status": "ENDED"}, format="json")

    def studied(self, minutes):
        session_id = self.start(self.user.pk).data["data"]["id"]
        started_at = timezone.now() - timedelta(minutes=minutes, seconds=1)
        StudySession.objects.filter(pk=session_id).update(started_at=started_at)
        return session_id

    def drink(self, starts, ends, user=None, drink_key="ice_americano"):
        now = timezone.now()
        DrinkOrder.objects.create(
            user=user or self.user,
            drink_key=drink_key,
            effect_starts_at=now - timedelta(minutes=starts),
            effect_ends_at=now - timedelta(minutes=ends),
        )

    def assert_bonus(self, minutes, bonus):
        data = self.end(self.studied(minutes)).data["data"]
        self.assertEqual((data["minutes"], data["bonus_points"], data["earned_points"]), (minutes, bonus, minutes + bonus))
        self.assertEqual(data["points"], minutes + bonus)
        self.assertEqual(PointTransaction.objects.get().amount, minutes + bonus)


class InternalStudyTest(StudyCase):
    def test_less_than_a_minute_gives_nothing(self):
        data = self.end(self.studied(0)).data["data"]
        self.assertEqual((data["minutes"], data["earned_points"]), (0, 0))
        self.assertFalse(PointTransaction.objects.exists())

    def test_long_study_gives_points_for_every_minute(self):
        data = self.end(self.studied(1500)).data["data"]
        self.assertEqual((data["minutes"], data["earned_points"], data["points"]), (1500, 1500, 1500))

    def test_a_drink_over_the_whole_study_doubles_the_points(self):
        self.drink(20, -10)
        self.assert_bonus(10, 10)

    def test_only_the_minutes_the_drink_lasted_are_paid(self):
        self.drink(80, 50)
        self.assert_bonus(60, 10)

    def test_a_drink_ordered_while_studying_counts_from_then(self):
        self.drink(10, -20)
        self.assert_bonus(60, 10)

    def test_drinks_in_a_row_are_added_up(self):
        self.drink(70, 40)
        self.drink(40, 10)
        self.assert_bonus(60, 50)

    def test_each_drink_pays_its_own_bonus(self):
        self.drink(60, 50, drink_key="latte")
        self.drink(50, 30, drink_key=OTHER_DRINK)
        self.drink(30, 25, drink_key="hot_coffee")
        self.assert_bonus(60, 10 * 2 + 20 * 3 + 5)

    def test_a_study_under_a_minute_gives_no_bonus(self):
        self.drink(20, -10, drink_key=OTHER_DRINK)
        data = self.end(self.studied(0.9)).data["data"]
        self.assertEqual((data["minutes"], data["bonus_points"], data["earned_points"]), (0, 0, 0))
        self.assertFalse(PointTransaction.objects.exists())

    def test_half_minutes_of_two_drinks_make_whole_points(self):
        self.drink(30, 29.5, drink_key="ice_americano")
        self.drink(29.5, 29, drink_key="hot_coffee")
        self.assert_bonus(60, 1)

    def test_other_people_and_finished_drinks_give_no_bonus(self):
        self.drink(20, -10, user=make_user("other"))
        self.drink(90, 60)
        self.drink(20, -10, drink_key="soju")
        self.assert_bonus(10, 0)

    def test_starting_again_discards_the_open_session(self):
        first = self.studied(600)
        second = self.studied(3)
        self.assert_error(self.end(first), 409, "STUDY_ALREADY_ENDED")
        self.assertEqual(self.end(second).data["data"]["points"], 3)
        self.assertIsNotNone(StudySession.objects.get(pk=first).discarded_at)

    def test_only_ended_is_accepted(self):
        response = self.client.patch(f"{self.path}/{self.studied(0)}", {"status": "PAUSED"}, format="json")
        self.assert_error(response, 400, "VALIDATION_ERROR")

    def test_start_and_end_give_points(self):
        response = self.start(self.user.pk)
        self.assertEqual(response.status_code, 201, response.data)
        session_id = response.data["data"]["id"]
        StudySession.objects.filter(pk=session_id).update(started_at=timezone.now() - timedelta(minutes=5))
        response = self.end(session_id)
        self.assertEqual(response.data["data"]["earned_points"], 5)
        self.assert_error(self.end(session_id), 409, "STUDY_ALREADY_ENDED")

    def test_unknown_user_and_session(self):
        self.assert_error(self.start(uuid.uuid4()), 404, "NOT_FOUND")
        self.assert_error(self.end(uuid.uuid4()), 404, "NOT_FOUND")


class StudyTotalTest(StudyCase):
    def setUp(self):
        super().setUp()
        self.profile = Profile.objects.create(user=self.user, participation_status="SEEKING")

    def total(self):
        return Profile.objects.get(pk=self.profile.pk).study_minutes

    def test_each_study_is_added_without_its_leftover_seconds(self):
        self.end(self.studied(0.9))
        self.assertEqual(self.total(), 0)
        self.end(self.studied(1.9))
        self.end(self.studied(2.9))
        self.assertEqual(self.total(), 3)

    def test_the_drink_bonus_is_not_study_time(self):
        self.drink(20, -10)
        self.assert_bonus(10, 10)
        self.assertEqual(self.total(), 10)

    def test_open_and_discarded_studies_are_left_out(self):
        self.studied(600)
        self.studied(30)
        self.assertEqual(self.total(), 0)

    def test_ending_twice_adds_once(self):
        session_id = self.studied(5)
        self.end(session_id)
        self.end(session_id)
        self.assertEqual(self.total(), 5)

    def test_only_the_student_who_studied_gets_it(self):
        other = Profile.objects.create(user=make_user("other"), participation_status="SEEKING")
        self.end(self.studied(5))
        self.assertEqual(Profile.objects.get(pk=other.pk).study_minutes, 0)

    def test_the_profile_does_not_look_edited(self):
        self.end(self.studied(5))
        self.assertEqual(Profile.objects.get(pk=self.profile.pk).updated_at, self.profile.updated_at)

    def test_a_failed_total_undoes_the_end_and_the_points(self):
        session_id = self.studied(5)
        with mock.patch("profiles.services.add_study_minutes", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                services.end_study(self.user.pk, session_id)
        self.assertIsNone(StudySession.objects.get(pk=session_id).ended_at)
        self.assertFalse(PointTransaction.objects.exists())
        self.assertEqual(self.total(), 0)


class ChatMessageTest(InternalCase):
    def send(self, content, channel_no=1, sent_at=None, sender_id=None):
        body = {
            "sender_id": str(sender_id or self.user.pk),
            "channel_no": channel_no,
            "content": content,
            "sent_at": (sent_at or timezone.now()).isoformat(),
        }
        return self.client.post("/internal/v1/chat-messages", body, format="json")

    def history(self, **query):
        self.client.force_authenticate(user=self.user)
        return self.client.get("/api/v1/chat-messages", query)

    def test_saves_a_message(self):
        response = self.send("안녕하세요")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(str(ChatMessage.objects.get().pk), response.data["data"]["id"])

    def test_refuses_an_unknown_sender_and_bad_content(self):
        self.assert_error(self.send("hi", sender_id=uuid.uuid4()), 404, "NOT_FOUND")
        self.assert_error(self.send(" "), 400, "VALIDATION_ERROR")
        self.assert_error(self.send("a" * 501), 400, "VALIDATION_ERROR")

    def test_pages_back_from_the_newest_in_one_channel(self):
        base = timezone.now()
        for n in range(5):
            self.send(f"m{n}", sent_at=base + timedelta(seconds=n))
        self.send("other", channel_no=2, sent_at=base)
        first = self.history(channel_no=1, size=2)
        self.assertEqual([m["content"] for m in first.data["data"]["items"]], ["m4", "m3"])
        second = self.history(channel_no=1, size=2, before=first.data["meta"]["next_cursor"])
        self.assertEqual([m["content"] for m in second.data["data"]["items"]], ["m2", "m1"])
        third = self.history(channel_no=1, size=2, before=second.data["meta"]["next_cursor"])
        self.assertEqual([m["content"] for m in third.data["data"]["items"]], ["m0"])
        self.assertIsNone(third.data["meta"]["next_cursor"])

    def test_history_shows_a_sender_without_a_nickname_as_nameless(self):
        self.send("hi")
        User.objects.filter(pk=self.user.pk).update(nickname=None)
        items = self.history(channel_no=1).data["data"]["items"]
        self.assertEqual(items[0]["sender"], {"user_id": str(self.user.pk), "nickname": "이름 없음"})

    def test_history_hides_the_name_of_a_withdrawn_sender(self):
        sender = make_user("api_gone")
        self.send("bye", sender_id=sender.pk)
        sender.delete()
        items = self.history(channel_no=1).data["data"]["items"]
        self.assertEqual(items[0]["sender"], {"user_id": str(sender.pk), "nickname": "탈퇴한 사용자"})

    def test_history_needs_a_channel(self):
        self.assert_error(self.history(), 400, "VALIDATION_ERROR")


class InternalPositionTest(InternalCase):
    def record(self, user_id, x=1.0, seconds=0):
        at = self.base + timedelta(seconds=seconds)
        return {"user_id": str(user_id), "map_key": "cafe", "x": x, "y": 2.0, "direction": "SE", "updated_at": at.isoformat()}

    def save(self, *records):
        response = self.client.put("/internal/v1/positions", {"positions": list(records)}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        return response.data["data"]

    def setUp(self):
        super().setUp()
        self.base = timezone.now() - timedelta(minutes=1)

    def test_creates_then_updates_and_ignores_older_values(self):
        self.assertEqual(self.save(self.record(self.user.pk, 1.0, 10))["saved_count"], 1)
        self.assertEqual(CharacterPosition.objects.get().updated_at, self.base + timedelta(seconds=10))
        self.assertEqual(self.save(self.record(self.user.pk, 2.0, 5))["saved_count"], 0)
        self.assertEqual(CharacterPosition.objects.get().x, 1.0)
        self.assertEqual(self.save(self.record(self.user.pk, 3.0, 20))["saved_count"], 1)
        self.assertEqual(CharacterPosition.objects.get().x, 3.0)

    def test_keeps_the_newest_of_a_repeated_user(self):
        self.save(self.record(self.user.pk, 2.0, 2), self.record(self.user.pk, 1.0, 1))
        self.assertEqual(CharacterPosition.objects.get().x, 2.0)

    def test_saves_many_with_the_same_number_of_queries(self):
        others = [make_user(f"user{n}") for n in range(5)]
        CharacterPosition.objects.create(user=others[0], map_key="cafe", x=0, y=0, direction="S")
        CharacterPosition.objects.update(updated_at=self.base)
        records = [self.record(u.pk, seconds=30) for u in others]
        with self.assertNumQueries(6):
            self.assertEqual(self.save(*records)["saved_count"], 5)

    def test_reports_unknown_users_and_saves_the_rest(self):
        missing = uuid.uuid4()
        result = self.save(self.record(self.user.pk), self.record(missing))
        self.assertEqual(result, {"saved_count": 1, "failed": [{"user_id": str(missing), "code": "NOT_FOUND"}]})

    def test_returns_the_saved_character(self):
        path = f"/internal/v1/characters/{self.user.pk}"
        self.assert_error(self.client.get(path), 404, "NOT_FOUND")
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        data = self.client.get(path).data["data"]
        self.assertEqual((data["avatar_key"], data["outfit"]), ("base", SAVED_OUTFIT))
        self.assertEqual(data["nickname"], self.user.nickname)
        self.assertIsNone(data["pet"])

    def test_returns_the_pet_taken_out(self):
        Character.objects.create(user=self.user, avatar_key="base", skin_color=SKIN, outfit=OUTFIT)
        give_points(self.user, 1000)
        services.buy_item(self.user.pk, PET)
        services.rename_pet(self.user.pk, "puppy", "콩이")
        services.save_active_pet(self.user.pk, "puppy")
        data = self.client.get(f"/internal/v1/characters/{self.user.pk}").data["data"]
        self.assertEqual(data["pet"], {"pet_key": "puppy", "nickname": "콩이"})
        Pet.objects.update(pet_key="retired_pet")
        self.assertIsNone(self.client.get(f"/internal/v1/characters/{self.user.pk}").data["data"]["pet"])


class PositionRaceTest(TransactionTestCase):
    def test_saving_a_new_position_at_the_same_time_keeps_the_newest(self):
        user = make_user()
        base = timezone.now()
        barrier = threading.Barrier(4)
        errors = []

        def run(n):
            try:
                barrier.wait()
                value = {"user_id": user.pk, "map_key": "cafe", "x": float(n), "y": 0.0, "direction": "S"}
                services.save_positions([{**value, "updated_at": base + timedelta(seconds=n)}])
            except Exception as error:
                errors.append(error)
            finally:
                connection.close()

        threads = [threading.Thread(target=run, args=(n,)) for n in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(CharacterPosition.objects.get().x, 3.0)
