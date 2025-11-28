from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Task
from .serializers import TaskSerializer

class AnalyzeTasksView(APIView):
    def post(self, request):
        # placeholder: just echo payload for now
        return Response({"detail": "Implement scorer and persistence next."}, status=status.HTTP_200_OK)

class SuggestTasksView(APIView):
    def get(self, request):
        return Response({"detail": "Implement suggest logic next."}, status=status.HTTP_200_OK)
