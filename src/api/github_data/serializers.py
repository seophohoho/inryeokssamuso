from rest_framework import serializers


class GithubCallbackSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=200)
    state = serializers.CharField(max_length=500)
