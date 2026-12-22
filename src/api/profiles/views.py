from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.exceptions import ApiError
from common.responses import success
from profiles import photos, selectors, services
from profiles.serializers import OnboardingSerializer, ProfileSaveSerializer, ProfileSerializer, ProjectSerializer


class MyProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        detail = selectors.get_profile_detail(request.user.pk)
        if detail is None:
            raise ApiError("NOT_FOUND", "프로필이 없습니다.", 404)
        return success(detail)

    def put(self, request):
        serializer = ProfileSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.save_profile(request.user, serializer.validated_data))

    def patch(self, request):
        serializer = ProfileSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return success(services.update_profile(request.user.pk, serializer.validated_data))


class ProfilePhotoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, photo_key):
        if not selectors.exists_photo(photo_key):
            raise ApiError("NOT_FOUND", "사진이 없습니다.", 404)
        return HttpResponse(
            content_type=photos.CONTENT_TYPE,
            headers={
                "X-Accel-Redirect": photos.internal_path_of(photo_key),
                "Cache-Control": "private, max-age=86400",
            },
        )


class MyProjectsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = services.add_project(request.user.pk, serializer.validated_data)
        return success(selectors.project_data(project), status=201)


class MyProjectView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, project_id):
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = services.replace_project(request.user.pk, project_id, serializer.validated_data)
        return success(selectors.project_data(project))

    def delete(self, request, project_id):
        services.remove_project(request.user.pk, project_id)
        return success(None)


class MyOnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        serializer = OnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success(services.complete_onboarding(request.user, serializer.validated_data))
