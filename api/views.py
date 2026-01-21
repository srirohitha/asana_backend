from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.http import HttpResponseNotAllowed
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from .exceptions import IsAuthenticatedCustom
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError, NotFound
from urllib.parse import urlparse, parse_qs
from datetime import date
from .models import (
    User, Workspace, Team, Project, Task, Section, Tag,
    ProjectMembership, WorkspaceMembership, TaskTag,
    Story, Attachment, CustomField, ProjectStatus, Event, Webhook,
    Allocation, Portfolio, PortfolioMembership, Goal, TimePeriod,
    Budget, TimeTrackingEntry, TeamMembership, StatusUpdate,
    ProjectTemplate, TaskTemplate, ProjectBrief, UserTaskList, Job
)
from .serializers import (
    UserSerializer, WorkspaceSerializer, TeamSerializer, ProjectSerializer,
    TaskSerializer, SectionSerializer, TagSerializer,
    ProjectMembershipSerializer, WorkspaceMembershipSerializer,
    StorySerializer, AttachmentSerializer, CustomFieldSerializer,
    ProjectStatusSerializer, EventSerializer, WebhookSerializer,
    AllocationSerializer, PortfolioSerializer, PortfolioCompactSerializer,
    PortfolioMembershipSerializer, GoalSerializer, GoalCompactSerializer,
    TimePeriodSerializer, BudgetSerializer, TimeTrackingEntrySerializer,
    TeamMembershipSerializer, StatusUpdateSerializer, ProjectTemplateSerializer,
    TaskTemplateSerializer, ProjectBriefSerializer, UserTaskListSerializer,
    JobSerializer, TaskCompactSerializer, UserCompactSerializer,
    CreateUserSerializer, CreateWorkspaceSerializer, CreateTeamSerializer,
    CreateProjectSerializer, CreateTaskSerializer, CreateTagSerializer,
    CreateStorySerializer, CreateAttachmentSerializer, CreateCustomFieldSerializer,
    CreateProjectStatusSerializer, CreateWebhookSerializer,
    CreateAllocationSerializer, CreatePortfolioSerializer, CreateGoalSerializer,
    CreateBudgetSerializer, CreateTimeTrackingEntrySerializer, CreateStatusUpdateSerializer,
    CreateProjectBriefSerializer,
    AddProjectMembersSerializer, AddTaskFollowersSerializer
)
import uuid


def _default_gid():
    return str(uuid.uuid4().hex)[:16]


def _get_default_workspace():
    workspace = Workspace.objects.first()
    if workspace:
        return workspace
    return Workspace.objects.create(
        gid=_default_gid(),
        name='Default Workspace',
        is_organization=True,
    )


def _get_default_user(workspace=None):
    user = User.objects.first()
    if not user:
        user = User.objects.create(
            gid=_default_gid(),
            name='Default User',
            email='default.user@example.com',
        )
    if workspace:
        WorkspaceMembership.objects.get_or_create(
            user=user,
            workspace=workspace,
            defaults={'gid': _default_gid()},
        )
    return user


def _get_default_team(workspace=None):
    workspace = workspace or _get_default_workspace()
    team = Team.objects.filter(organization=workspace).first()
    if team:
        return team
    return Team.objects.create(
        gid=_default_gid(),
        name='Default Team',
        organization=workspace,
    )


def _get_default_project(workspace=None, team=None, owner=None):
    workspace = workspace or _get_default_workspace()
    team = team or _get_default_team(workspace)
    owner = owner or _get_default_user(workspace)
    project = Project.objects.filter(workspace=workspace).first()
    if project:
        return project
    return Project.objects.create(
        gid=_default_gid(),
        name='Default Project',
        workspace=workspace,
        team=team,
        owner=owner,
    )


def _get_default_task(workspace=None, assignee=None):
    workspace = workspace or _get_default_workspace()
    assignee = assignee or _get_default_user(workspace)
    task = Task.objects.filter(workspace=workspace).first()
    if task:
        return task
    return Task.objects.create(
        gid=_default_gid(),
        name='Default Task',
        workspace=workspace,
        assignee=assignee,
    )


class AsanaAPIView(APIView):
    """
    Base APIView that properly handles unsupported HTTP methods.
    Returns 405 Method Not Allowed for unsupported methods before authentication.
    """
    # Allow all HTTP methods to reach dispatch(), where we properly handle them
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']
    
    def dispatch(self, request, *args, **kwargs):
        # Always block TRACE
        if request.method.upper() == 'TRACE':
            return HttpResponseNotAllowed(self._allowed_methods())
        # Check if the view actually supports this method
        handler = getattr(self, request.method.lower(), None)
        if not handler or request.method.lower() not in ['get', 'post', 'put', 'patch', 'delete', 'head', 'options']:
            # Method not implemented by this view - return 405
            return HttpResponseNotAllowed(self._allowed_methods())
        return super().dispatch(request, *args, **kwargs)


class AsanaPagination(PageNumberPagination):
    """Custom pagination class matching Asana's pagination"""
    page_size = 100
    page_size_query_param = 'limit'
    max_page_size = 100

    def _build_page(self, link):
        if not link:
            return None
        parsed = urlparse(link)
        query = parse_qs(parsed.query)
        offset_values = query.get('offset')
        if not offset_values:
            return None
        offset = offset_values[0]
        path = parsed.path
        if parsed.query:
            path = f"{parsed.path}?{parsed.query}"
        return {'offset': offset, 'path': path, 'uri': link}

    def get_paginated_response(self, data):
        """Return paginated response in Asana format"""
        return Response({
            'data': data,
            'next_page': self._build_page(self.get_next_link()),
            'prev_page': self._build_page(self.get_previous_link()),
        })


class AsanaListAPIView(generics.ListAPIView):
    """Base List-only API with Asana-style responses"""
    pagination_class = AsanaPagination
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']

    def dispatch(self, request, *args, **kwargs):
        if request.method.upper() in ['TRACE', 'DELETE', 'PUT', 'PATCH', 'POST']:
            return HttpResponseNotAllowed(['GET'])
        return super().dispatch(request, *args, **kwargs)


class AsanaListCreateAPIView(generics.ListCreateAPIView):
    """Base List/Create API with Asana-style responses"""
    pagination_class = AsanaPagination
    # Allow all HTTP methods to reach dispatch(), where we properly handle them
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']

    def dispatch(self, request, *args, **kwargs):
        # List endpoints only support GET and POST
        if request.method.upper() in ['TRACE', 'DELETE', 'PUT', 'PATCH']:
            return HttpResponseNotAllowed(['GET', 'POST'])
        return super().dispatch(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response({'data': serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        instance = serializer.instance
        read_serializer = self.get_serializer(instance)
        headers = self.get_success_headers(read_serializer.data)
        return Response({'data': read_serializer.data}, status=status.HTTP_201_CREATED, headers=headers)


class AsanaRetrieveAPIView(generics.RetrieveAPIView):
    """Base Retrieve-only API (GET only)"""
    # Allow all HTTP methods to reach dispatch(), where we properly handle them
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']

    def dispatch(self, request, *args, **kwargs):
        # Retrieve endpoints only support GET
        if request.method.upper() in ['TRACE', 'DELETE', 'PUT', 'POST', 'PATCH']:
            return HttpResponseNotAllowed(['GET'])
        return super().dispatch(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """Get single object with Asana-style response"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


class AsanaRetrieveUpdateAPIView(generics.RetrieveUpdateAPIView):
    """Base Retrieve/Update API (GET and PUT only, no DELETE)"""
    # Allow all HTTP methods to reach dispatch(), where we properly handle them
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']

    def dispatch(self, request, *args, **kwargs):
        # Asana API uses PUT for updates, not PATCH - explicitly block PATCH
        if request.method.upper() == 'PATCH':
            return HttpResponseNotAllowed(['GET', 'PUT'])
        # Block TRACE, DELETE, POST
        if request.method.upper() in ['TRACE', 'DELETE', 'POST']:
            return HttpResponseNotAllowed(['GET', 'PUT'])
        return super().dispatch(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        """Get single object with Asana-style response"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})

    def update(self, request, *args, **kwargs):
        """Update object with Asana-style response"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data.get('data', {}), partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response({'data': serializer.data})


class AsanaRetrieveDestroyAPIView(generics.RetrieveDestroyAPIView):
    """Base Retrieve/Destroy API (GET and DELETE only, no PUT)"""
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']

    def dispatch(self, request, *args, **kwargs):
        if request.method.upper() in ['TRACE', 'POST', 'PUT', 'PATCH']:
            return HttpResponseNotAllowed(['GET', 'DELETE'])
        return super().dispatch(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})

    def destroy(self, request, *args, **kwargs):
        super().destroy(request, *args, **kwargs)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AsanaRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Base Retrieve/Update/Destroy API with Asana-style responses"""
    # Allow all HTTP methods to reach dispatch(), where we properly handle them
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options', 'trace']

    def dispatch(self, request, *args, **kwargs):
        # Asana API uses PUT for updates, not PATCH - explicitly block PATCH
        if request.method.upper() == 'PATCH':
            return HttpResponseNotAllowed(['GET', 'PUT', 'DELETE'])
        # Block TRACE and other unsupported methods
        if request.method.upper() in ['TRACE', 'POST']:
            return HttpResponseNotAllowed(['GET', 'PUT', 'DELETE'])
        return super().dispatch(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response({'data': serializer.data})

    def destroy(self, request, *args, **kwargs):
        super().destroy(request, *args, **kwargs)
        return Response(status=status.HTTP_204_NO_CONTENT)


# User views
class UserListCreateView(AsanaListCreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_serializer_class(self):
        return CreateUserSerializer if self.request.method == 'POST' else UserSerializer

    def perform_create(self, serializer):
        gid = str(uuid.uuid4().hex)[:16]
        serializer.save(gid=gid)


class UserDetailView(AsanaRetrieveUpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class UserMeView(AsanaAPIView):

    def get(self, request):
        user = User.objects.first()
        if not user:
            return Response({'errors': [{'message': 'No users found'}]}, status=status.HTTP_404_NOT_FOUND)
        return Response({'data': UserSerializer(user).data})


# Workspace views
class WorkspaceListCreateView(AsanaListCreateAPIView):
    queryset = Workspace.objects.all()
    serializer_class = WorkspaceSerializer

    def get_serializer_class(self):
        return CreateWorkspaceSerializer if self.request.method == 'POST' else WorkspaceSerializer

    def perform_create(self, serializer):
        gid = str(uuid.uuid4().hex)[:16]
        serializer.save(gid=gid)


class WorkspaceDetailView(AsanaRetrieveUpdateAPIView):
    queryset = Workspace.objects.all()
    serializer_class = WorkspaceSerializer


class WorkspaceTeamsView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        teams = Team.objects.filter(organization=workspace)
        return Response({'data': TeamSerializer(teams, many=True).data})


class WorkspaceProjectsView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        projects = Project.objects.filter(workspace=workspace)
        return Response({'data': ProjectSerializer(projects, many=True).data})


class WorkspaceTasksView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        tasks = Task.objects.filter(workspace=workspace)
        return Response({'data': TaskSerializer(tasks, many=True).data})


class WorkspaceTagsView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        tags = Tag.objects.filter(workspace=workspace)
        return Response({'data': TagSerializer(tags, many=True).data})


# Team views
class TeamListCreateView(AsanaListCreateAPIView):
    queryset = Team.objects.all()
    serializer_class = TeamSerializer

    def get_serializer_class(self):
        return CreateTeamSerializer if self.request.method == 'POST' else TeamSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        organization_gid = serializer.validated_data.pop('organization', None)
        organization = get_object_or_404(Workspace, gid=organization_gid) if organization_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Team'
        serializer.save(gid=gid, organization=organization)


class TeamDetailView(AsanaRetrieveUpdateAPIView):
    queryset = Team.objects.all()
    serializer_class = TeamSerializer


class TeamProjectsView(AsanaAPIView):

    def get(self, request, team_gid):
        team = get_object_or_404(Team, gid=team_gid)
        projects = Project.objects.filter(team=team)
        return Response({'data': ProjectSerializer(projects, many=True).data})


# Project views
class ProjectListCreateView(AsanaListCreateAPIView):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer

    def get_serializer_class(self):
        return CreateProjectSerializer if self.request.method == 'POST' else ProjectSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Project'
        team_gid = serializer.validated_data.get('team')
        if team_gid:
            serializer.validated_data['team'] = get_object_or_404(Team, gid=team_gid)
        elif not serializer.validated_data.get('team'):
            serializer.validated_data['team'] = _get_default_team(workspace)
        owner_gid = serializer.validated_data.get('owner')
        if owner_gid:
            serializer.validated_data['owner'] = get_object_or_404(User, gid=owner_gid)
        elif not serializer.validated_data.get('owner'):
            serializer.validated_data['owner'] = _get_default_user(workspace)
        serializer.save(gid=gid, workspace=workspace)


class ProjectDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer


class ProjectTasksView(AsanaAPIView):

    def get(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        tasks = Task.objects.filter(projects=project)
        return Response({'data': TaskSerializer(tasks, many=True).data})


class ProjectAddMembersView(AsanaAPIView):

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        serializer = AddProjectMembersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        members_gids = serializer.validated_data['members']
        created_memberships = []
        for member_gid in members_gids:
            if member_gid == 'me':
                continue
            user = get_object_or_404(User, gid=member_gid)
            membership, created = ProjectMembership.objects.get_or_create(
                user=user,
                project=project,
                defaults={'gid': str(uuid.uuid4().hex)[:16]}
            )
            if created:
                created_memberships.append(ProjectMembershipSerializer(membership).data)
        return Response({'data': created_memberships})


# Task views
class TaskListCreateView(AsanaListCreateAPIView):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    def get_serializer_class(self):
        return CreateTaskSerializer if self.request.method == 'POST' else TaskSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Task'
        assignee_gid = serializer.validated_data.get('assignee')
        if assignee_gid:
            serializer.validated_data['assignee'] = get_object_or_404(User, gid=assignee_gid)
        elif not serializer.validated_data.get('assignee'):
            serializer.validated_data['assignee'] = _get_default_user(workspace)
        projects_gids = serializer.validated_data.pop('projects', [])
        projects = [get_object_or_404(Project, gid=pid) for pid in projects_gids]
        task = serializer.save(gid=gid, workspace=workspace)
        task.projects.set(projects)
        return task


class TaskDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    def perform_update(self, serializer):
        task = self.get_object()
        old_completed = task.completed
        assignee_gid = serializer.validated_data.get('assignee')
        if assignee_gid:
            serializer.validated_data['assignee'] = get_object_or_404(User, gid=assignee_gid)
        task = serializer.save()
        if task.completed and not old_completed:
            task.completed_at = timezone.now()
            task.save()
        return task


class TaskAddFollowersView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        serializer = AddTaskFollowersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Placeholder: would create follower relationships
        return Response({'data': []})


class TaskAddTagView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        tag_gid = request.data.get('tag')
        if not tag_gid:
            return Response({'errors': [{'message': 'tag field is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        tag = get_object_or_404(Tag, gid=tag_gid)
        task_tag, created = TaskTag.objects.get_or_create(task=task, tag=tag)
        if created:
            return Response({'data': {'task': TaskSerializer(task).data}})
        return Response({'errors': [{'message': 'Tag already added to task'}]}, status=status.HTTP_400_BAD_REQUEST)


class TaskRemoveTagView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        tag_gid = request.data.get('tag')
        if not tag_gid:
            return Response({'errors': [{'message': 'tag field is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        tag = get_object_or_404(Tag, gid=tag_gid)
        deleted_count, _ = TaskTag.objects.filter(task=task, tag=tag).delete()
        if deleted_count > 0:
            return Response({'data': {'task': TaskSerializer(task).data}})
        return Response({'errors': [{'message': 'Tag not found on task'}]}, status=status.HTTP_400_BAD_REQUEST)


# Tag views
class TagListCreateView(AsanaListCreateAPIView):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer

    def get_serializer_class(self):
        return CreateTagSerializer if self.request.method == 'POST' else TagSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Tag'
        serializer.save(gid=gid, workspace=workspace)


class TagDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


# Story views
class StoryListCreateView(AsanaListCreateAPIView):
    queryset = Story.objects.all()
    serializer_class = StorySerializer

    def get_serializer_class(self):
        return CreateStorySerializer if self.request.method == 'POST' else StorySerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        task_gid = serializer.validated_data.pop('task', None)
        task = get_object_or_404(Task, gid=task_gid) if task_gid else _get_default_task()
        serializer.save(gid=gid, task=task)


class StoryDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Story.objects.all()
    serializer_class = StorySerializer


# Attachment views
class AttachmentListCreateView(AsanaListCreateAPIView):
    queryset = Attachment.objects.all()
    serializer_class = AttachmentSerializer

    def get_serializer_class(self):
        return CreateAttachmentSerializer if self.request.method == 'POST' else AttachmentSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        task_gid = serializer.validated_data.pop('task', None)
        task = get_object_or_404(Task, gid=task_gid) if task_gid else _get_default_task()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Attachment'
        serializer.save(gid=gid, task=task)


class AttachmentDetailView(AsanaRetrieveDestroyAPIView):
    queryset = Attachment.objects.all()
    serializer_class = AttachmentSerializer


# Custom field views
class CustomFieldListCreateView(AsanaListCreateAPIView):
    queryset = CustomField.objects.all()
    serializer_class = CustomFieldSerializer

    def get_serializer_class(self):
        return CreateCustomFieldSerializer if self.request.method == 'POST' else CustomFieldSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Custom Field'
        serializer.save(gid=gid, workspace=workspace)


class CustomFieldDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = CustomField.objects.all()
    serializer_class = CustomFieldSerializer


# Project status views
class ProjectStatusListCreateView(AsanaListCreateAPIView):
    queryset = ProjectStatus.objects.all()
    serializer_class = ProjectStatusSerializer

    def get_serializer_class(self):
        return CreateProjectStatusSerializer if self.request.method == 'POST' else ProjectStatusSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        project_gid = serializer.validated_data.pop('project', None)
        project = get_object_or_404(Project, gid=project_gid) if project_gid else _get_default_project()
        if not serializer.validated_data.get('title'):
            serializer.validated_data['title'] = 'Default Status'
        serializer.save(gid=gid, project=project)


class ProjectStatusDetailView(AsanaRetrieveDestroyAPIView):
    queryset = ProjectStatus.objects.all()
    serializer_class = ProjectStatusSerializer


# Webhook views
class WebhookListCreateView(AsanaListCreateAPIView):
    queryset = Webhook.objects.all()
    serializer_class = WebhookSerializer

    def get_serializer_class(self):
        return CreateWebhookSerializer if self.request.method == 'POST' else WebhookSerializer

    def perform_create(self, serializer):
        gid = str(uuid.uuid4().hex)[:16]
        workspace_gid = serializer.validated_data.pop('workspace')
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        serializer.save(gid=gid, workspace=workspace)


class WebhookDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Webhook.objects.all()
    serializer_class = WebhookSerializer


# Allocation views
class AllocationListCreateView(AsanaListCreateAPIView):
    queryset = Allocation.objects.all()
    serializer_class = AllocationSerializer

    def get_serializer_class(self):
        return CreateAllocationSerializer if self.request.method == 'POST' else AllocationSerializer

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        default_user = _get_default_user(workspace)
        default_project = _get_default_project(workspace)
        serializer.validated_data.setdefault('resource', {
            'gid': default_user.gid,
            'resource_type': 'user',
            'name': default_user.name,
        })
        serializer.validated_data.setdefault('work_object', {
            'gid': default_project.gid,
            'resource_type': 'project',
            'name': default_project.name,
        })
        serializer.validated_data.setdefault('effort_value', 100)
        serializer.validated_data.setdefault('effort_unit', 'percentage')
        serializer.validated_data.setdefault('start_on', date.today())
        serializer.save(gid=gid, workspace=workspace)


class AllocationDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Allocation.objects.all()
    serializer_class = AllocationSerializer


# Section views
class SectionListCreateView(AsanaListCreateAPIView):
    queryset = Section.objects.all()
    serializer_class = SectionSerializer

    def get_queryset(self):
        queryset = Section.objects.all()
        project_gid = self.request.query_params.get('project')
        if project_gid:
            queryset = queryset.filter(project__gid=project_gid)
        return queryset

    def perform_create(self, serializer):
        gid = _default_gid()
        project_gid = self.request.data.get('project')
        project = get_object_or_404(Project, gid=project_gid) if project_gid else _get_default_project()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Section'
        serializer.save(gid=gid, project=project)


class SectionDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Section.objects.all()
    serializer_class = SectionSerializer


class ProjectSectionsView(AsanaAPIView):

    def get(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        sections = Section.objects.filter(project=project)
        return Response({'data': SectionSerializer(sections, many=True).data})

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        gid = str(uuid.uuid4().hex)[:16]
        name = request.data.get('name')
        if not name:
            return Response({'errors': [{'message': 'name is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        section = Section.objects.create(gid=gid, name=name, project=project)
        return Response({'data': SectionSerializer(section).data}, status=status.HTTP_201_CREATED)


class SectionTasksView(AsanaAPIView):

    def get(self, request, section_gid):
        section = get_object_or_404(Section, gid=section_gid)
        # For simplicity, return tasks from the section's project
        tasks = Task.objects.filter(projects=section.project)
        return Response({'data': TaskSerializer(tasks, many=True).data})


# Portfolio views
class PortfolioListCreateView(AsanaListCreateAPIView):
    queryset = Portfolio.objects.all()
    serializer_class = PortfolioSerializer

    def get_serializer_class(self):
        return CreatePortfolioSerializer if self.request.method == 'POST' else PortfolioSerializer

    def get_queryset(self):
        queryset = Portfolio.objects.all()
        workspace_gid = self.request.query_params.get('workspace')
        owner_gid = self.request.query_params.get('owner')
        if workspace_gid:
            queryset = queryset.filter(workspace__gid=workspace_gid)
        if owner_gid:
            queryset = queryset.filter(owner__gid=owner_gid)
        return queryset

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Portfolio'
        serializer.save(gid=gid, workspace=workspace)


class PortfolioDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Portfolio.objects.all()
    serializer_class = PortfolioSerializer


class PortfolioItemsView(AsanaAPIView):

    def get(self, request, portfolio_gid):
        portfolio = get_object_or_404(Portfolio, gid=portfolio_gid)
        # For simplicity, return projects in the same workspace
        projects = Project.objects.filter(workspace=portfolio.workspace)
        from .serializers import ProjectCompactSerializer
        return Response({'data': ProjectCompactSerializer(projects, many=True).data})


class PortfolioMembershipsView(AsanaAPIView):

    def get(self, request):
        memberships = PortfolioMembership.objects.all()
        portfolio_gid = request.query_params.get('portfolio')
        user_gid = request.query_params.get('user')
        if portfolio_gid:
            memberships = memberships.filter(portfolio__gid=portfolio_gid)
        if user_gid:
            memberships = memberships.filter(user__gid=user_gid)
        return Response({'data': PortfolioMembershipSerializer(memberships, many=True).data})


# Goal views
class GoalListCreateView(AsanaListCreateAPIView):
    queryset = Goal.objects.all()
    serializer_class = GoalSerializer

    def get_serializer_class(self):
        return CreateGoalSerializer if self.request.method == 'POST' else GoalSerializer

    def get_queryset(self):
        queryset = Goal.objects.all()
        workspace_gid = self.request.query_params.get('workspace')
        team_gid = self.request.query_params.get('team')
        if workspace_gid:
            queryset = queryset.filter(workspace__gid=workspace_gid)
        if team_gid:
            queryset = queryset.filter(team__gid=team_gid)
        return queryset

    def perform_create(self, serializer):
        gid = _default_gid()
        workspace_gid = serializer.validated_data.pop('workspace', None)
        workspace = get_object_or_404(Workspace, gid=workspace_gid) if workspace_gid else _get_default_workspace()
        if not serializer.validated_data.get('name'):
            serializer.validated_data['name'] = 'Default Goal'
        team_gid = serializer.validated_data.pop('team', None)
        owner_gid = serializer.validated_data.pop('owner', None)
        team = get_object_or_404(Team, gid=team_gid) if team_gid else _get_default_team(workspace)
        owner = get_object_or_404(User, gid=owner_gid) if owner_gid else _get_default_user(workspace)
        serializer.save(gid=gid, workspace=workspace, team=team, owner=owner)


class GoalDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Goal.objects.all()
    serializer_class = GoalSerializer


# Time period views
class TimePeriodListView(AsanaListAPIView):
    queryset = TimePeriod.objects.all()
    serializer_class = TimePeriodSerializer

    def get_queryset(self):
        queryset = TimePeriod.objects.all()
        start_on = self.request.query_params.get('start_on')
        end_on = self.request.query_params.get('end_on')

        if start_on in ('', 'null'):
            start_on = None
        if end_on in ('', 'null'):
            end_on = None

        if start_on:
            try:
                date.fromisoformat(start_on)
            except ValueError as exc:
                raise ValidationError({'start_on': ['Invalid date format.']}) from exc
            queryset = queryset.filter(start_on__gte=start_on)
        if end_on:
            try:
                date.fromisoformat(end_on)
            except ValueError as exc:
                raise ValidationError({'end_on': ['Invalid date format.']}) from exc
            queryset = queryset.filter(end_on__lte=end_on)
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response({'data': serializer.data})


class TimePeriodDetailView(AsanaRetrieveAPIView):
    queryset = TimePeriod.objects.all()
    serializer_class = TimePeriodSerializer
    permission_classes = [IsAuthenticatedCustom]
    http_method_names = ['get', 'head', 'options']

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


# Budget views
class BudgetListCreateView(AsanaListCreateAPIView):
    queryset = Budget.objects.all()
    serializer_class = BudgetSerializer

    def get_serializer_class(self):
        return CreateBudgetSerializer if self.request.method == 'POST' else BudgetSerializer

    def get_queryset(self):
        queryset = Budget.objects.all()
        parent_gid = self.request.query_params.get('parent')
        if parent_gid:
            queryset = queryset.filter(parent__gid=parent_gid)
        return queryset

    def perform_create(self, serializer):
        gid = _default_gid()
        parent_gid = serializer.validated_data.pop('parent', None)
        parent = get_object_or_404(Project, gid=parent_gid) if parent_gid else _get_default_project()
        if not serializer.validated_data.get('budget_type'):
            serializer.validated_data['budget_type'] = 'cost'
        serializer.save(gid=gid, parent=parent)


class BudgetDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = Budget.objects.all()
    serializer_class = BudgetSerializer


# Time tracking views
class TimeTrackingEntryListCreateView(AsanaListAPIView):
    queryset = TimeTrackingEntry.objects.all()
    serializer_class = TimeTrackingEntrySerializer

    def get_queryset(self):
        queryset = TimeTrackingEntry.objects.all()
        task_gid = self.request.query_params.get('task')
        if task_gid:
            queryset = queryset.filter(task__gid=task_gid)
        return queryset

    def perform_create(self, serializer):
        gid = str(uuid.uuid4().hex)[:16]
        task_gid = serializer.validated_data.pop('task')
        task = get_object_or_404(Task, gid=task_gid)
        user = User.objects.first()  # Simplified - should use authenticated user
        serializer.save(gid=gid, task=task, created_by=user)


class TimeTrackingEntryDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = TimeTrackingEntry.objects.all()
    serializer_class = TimeTrackingEntrySerializer
    permission_classes = [IsAuthenticatedCustom]
    http_method_names = ['get', 'put', 'patch', 'delete', 'head', 'options']


class TaskTimeTrackingEntriesView(AsanaAPIView):

    def get(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        entries = TimeTrackingEntry.objects.filter(task=task)
        return Response({'data': TimeTrackingEntrySerializer(entries, many=True).data})

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        data = request.data.get('data', request.data)
        serializer = CreateTimeTrackingEntrySerializer(data=data)
        serializer.is_valid(raise_exception=False)
        validated = serializer.validated_data

        duration_minutes = validated.get('duration_minutes') or 1
        entered_on = validated.get('entered_on') or date.today()
        created_by = _get_default_user(task.workspace)

        entry = TimeTrackingEntry.objects.create(
            gid=_default_gid(),
            task=task,
            duration_minutes=duration_minutes,
            entered_on=entered_on,
            created_by=created_by,
        )
        return Response({'data': TimeTrackingEntrySerializer(entry).data}, status=status.HTTP_201_CREATED)

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        gid = str(uuid.uuid4().hex)[:16]
        duration = request.data.get('duration_minutes')
        if not duration:
            return Response({'errors': [{'message': 'duration_minutes is required'}]}, 
                          status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.first()
        entry = TimeTrackingEntry.objects.create(
            gid=gid,
            task=task,
            duration_minutes=duration,
            entered_on=request.data.get('entered_on', timezone.now().date()),
            created_by=user
        )
        return Response({'data': TimeTrackingEntrySerializer(entry).data}, status=status.HTTP_201_CREATED)


# Team membership views
class TeamMembershipListView(AsanaListAPIView):
    queryset = TeamMembership.objects.all()
    serializer_class = TeamMembershipSerializer

    def get_queryset(self):
        queryset = TeamMembership.objects.all()
        team_gid = self.request.query_params.get('team')
        user_gid = self.request.query_params.get('user')
        if team_gid:
            queryset = queryset.filter(team__gid=team_gid)
        if user_gid:
            queryset = queryset.filter(user__gid=user_gid)
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response({'data': serializer.data})


class TeamMembershipDetailView(AsanaRetrieveAPIView):
    queryset = TeamMembership.objects.all()
    serializer_class = TeamMembershipSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


class TeamUsersView(AsanaAPIView):
    permission_classes = [IsAuthenticatedCustom]
    http_method_names = ['get', 'head', 'options']

    def get(self, request, team_gid):
        team = get_object_or_404(Team, gid=team_gid)
        memberships = TeamMembership.objects.filter(team=team)
        users = [m.user for m in memberships]
        return Response({'data': UserSerializer(users, many=True).data})


class TeamAddUserView(AsanaAPIView):

    def post(self, request, team_gid):
        team = get_object_or_404(Team, gid=team_gid)
        user_gid = request.data.get('user')
        if not user_gid:
            return Response({'errors': [{'message': 'user is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        user = get_object_or_404(User, gid=user_gid)
        membership, created = TeamMembership.objects.get_or_create(
            user=user,
            team=team,
            defaults={'gid': str(uuid.uuid4().hex)[:16]}
        )
        return Response({'data': TeamMembershipSerializer(membership).data})


class TeamRemoveUserView(AsanaAPIView):

    def post(self, request, team_gid):
        team = get_object_or_404(Team, gid=team_gid)
        user_gid = request.data.get('user')
        if not user_gid:
            return Response({'errors': [{'message': 'user is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        user = get_object_or_404(User, gid=user_gid)
        TeamMembership.objects.filter(user=user, team=team).delete()
        return Response({'data': {}})


# Status update views
class StatusUpdateListCreateView(AsanaListCreateAPIView):
    queryset = StatusUpdate.objects.all()
    serializer_class = StatusUpdateSerializer

    def get_serializer_class(self):
        return CreateStatusUpdateSerializer if self.request.method == 'POST' else StatusUpdateSerializer

    def get_queryset(self):
        queryset = StatusUpdate.objects.all()
        parent_gid = self.request.query_params.get('parent')
        if parent_gid:
            queryset = queryset.filter(parent_gid=parent_gid)
        return queryset

    def perform_create(self, serializer):
        gid = _default_gid()
        parent_gid = serializer.validated_data.pop('parent', None)
        if not parent_gid:
            parent = _get_default_project()
            parent_gid = parent.gid
            parent_type = 'project'
        else:
            parent_type = 'project'
        if not serializer.validated_data.get('title'):
            serializer.validated_data['title'] = 'Default Status Update'
        if not serializer.validated_data.get('text'):
            serializer.validated_data['text'] = 'Status update text'
        if not serializer.validated_data.get('status_type'):
            serializer.validated_data['status_type'] = 'on_track'
        user = _get_default_user()
        serializer.save(gid=gid, parent_gid=parent_gid, parent_type=parent_type, created_by=user)


class StatusUpdateDetailView(AsanaRetrieveDestroyAPIView):
    queryset = StatusUpdate.objects.all()
    serializer_class = StatusUpdateSerializer


# Project template views
class ProjectTemplateListView(AsanaListAPIView):
    queryset = ProjectTemplate.objects.all()
    serializer_class = ProjectTemplateSerializer

    def get_queryset(self):
        queryset = ProjectTemplate.objects.all()
        team_gid = self.request.query_params.get('team')
        if team_gid:
            queryset = queryset.filter(team__gid=team_gid)
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response({'data': serializer.data})


class ProjectTemplateDetailView(generics.RetrieveDestroyAPIView):
    queryset = ProjectTemplate.objects.all()
    serializer_class = ProjectTemplateSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})

    def destroy(self, request, *args, **kwargs):
        super().destroy(request, *args, **kwargs)
        return Response({'data': {}})


class ProjectTemplateInstantiateView(AsanaAPIView):

    def post(self, request, project_template_gid):
        template = get_object_or_404(ProjectTemplate, gid=project_template_gid)
        # Create a job to handle async instantiation
        job_gid = str(uuid.uuid4().hex)[:16]
        job = Job.objects.create(
            gid=job_gid,
            resource_subtype='project_instantiation',
            status='succeeded'
        )
        # Create project from template
        project_gid = str(uuid.uuid4().hex)[:16]
        project_name = request.data.get('name', f"{template.name} (Copy)")
        project = Project.objects.create(
            gid=project_gid,
            name=project_name,
            workspace=template.team.organization,
            team=template.team,
            color=template.color
        )
        job.new_project_gid = project_gid
        job.save()
        return Response({'data': JobSerializer(job).data}, status=status.HTTP_201_CREATED)


# Task template views
class TaskTemplateListView(AsanaListAPIView):
    queryset = TaskTemplate.objects.all()
    serializer_class = TaskTemplateSerializer

    def get_queryset(self):
        queryset = TaskTemplate.objects.all()
        project_gid = self.request.query_params.get('project')
        if project_gid:
            queryset = queryset.filter(project__gid=project_gid)
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response({'data': serializer.data})


class TaskTemplateDetailView(generics.RetrieveDestroyAPIView):
    queryset = TaskTemplate.objects.all()
    serializer_class = TaskTemplateSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


# Project brief views
class ProjectBriefDetailView(AsanaRetrieveUpdateDestroyAPIView):
    queryset = ProjectBrief.objects.all()
    serializer_class = ProjectBriefSerializer


class ProjectBriefsView(AsanaAPIView):

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        serializer = CreateProjectBriefSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        gid = str(uuid.uuid4().hex)[:16]
        brief = ProjectBrief.objects.create(
            gid=gid,
            project=project,
            **serializer.validated_data
        )
        return Response({'data': ProjectBriefSerializer(brief).data}, status=status.HTTP_201_CREATED)


# User task list views
class UserTaskListDetailView(AsanaRetrieveAPIView):
    queryset = UserTaskList.objects.all()
    serializer_class = UserTaskListSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


class UserTaskListForUserView(AsanaAPIView):

    def get(self, request, user_gid):
        workspace_gid = request.query_params.get('workspace')
        # Treat empty string as missing/invalid - will return 404 on lookup
        if not workspace_gid:
            workspace_gid = 'invalid'
        
        user = get_object_or_404(User, gid=user_gid)
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        
        task_list, created = UserTaskList.objects.get_or_create(
            owner=user,
            workspace=workspace,
            defaults={
                'gid': str(uuid.uuid4().hex)[:16],
                'name': f"My Tasks in {workspace.name}"
            }
        )
        return Response({'data': UserTaskListSerializer(task_list).data})


class UserTaskListTasksView(AsanaAPIView):

    def get(self, request, user_task_list_gid):
        task_list = get_object_or_404(UserTaskList, gid=user_task_list_gid)
        tasks = Task.objects.filter(assignee=task_list.owner, workspace=task_list.workspace)
        return Response({'data': TaskSerializer(tasks, many=True).data})


# Job views
class JobDetailView(AsanaRetrieveAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


# Task operations
class TaskSubtasksView(AsanaAPIView):

    def get(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        subtasks = Task.objects.filter(parent=task)
        return Response({'data': TaskSerializer(subtasks, many=True).data})

    def post(self, request, task_gid):
        parent_task = get_object_or_404(Task, gid=task_gid)
        serializer = CreateTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        gid = str(uuid.uuid4().hex)[:16]
        workspace_gid = serializer.validated_data.pop('workspace', parent_task.workspace.gid)
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        
        subtask = Task.objects.create(
            gid=gid,
            workspace=workspace,
            parent=parent_task,
            **serializer.validated_data
        )
        return Response({'data': TaskSerializer(subtask).data}, status=status.HTTP_201_CREATED)


class TaskDependenciesView(AsanaAPIView):

    def get(self, request, task_gid):
        # Simplified - would need a proper dependency model
        return Response({'data': []})


class TaskDependentsView(AsanaAPIView):

    def get(self, request, task_gid):
        # Simplified - would need a proper dependency model
        return Response({'data': []})


class TaskDuplicateView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        job_gid = str(uuid.uuid4().hex)[:16]
        job = Job.objects.create(
            gid=job_gid,
            resource_subtype='duplicate_task',
            status='succeeded'
        )
        # Create duplicated task
        new_task_gid = str(uuid.uuid4().hex)[:16]
        new_task = Task.objects.create(
            gid=new_task_gid,
            name=request.data.get('name', f"{task.name} (Copy)"),
            workspace=task.workspace,
            assignee=task.assignee,
            notes=task.notes,
            resource_subtype=task.resource_subtype
        )
        job.new_task_gid = new_task_gid
        job.save()
        return Response({'data': JobSerializer(job).data}, status=status.HTTP_201_CREATED)


class TaskStoriesView(AsanaAPIView):

    def get(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        stories = Story.objects.filter(task=task)
        return Response({'data': StorySerializer(stories, many=True).data})

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        gid = str(uuid.uuid4().hex)[:16]
        user = User.objects.first()
        story = Story.objects.create(
            gid=gid,
            task=task,
            text=request.data.get('text', ''),
            html_text=request.data.get('html_text', ''),
            created_by=user
        )
        return Response({'data': StorySerializer(story).data}, status=status.HTTP_201_CREATED)


# Project operations
class ProjectDuplicateView(AsanaAPIView):

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        job_gid = str(uuid.uuid4().hex)[:16]
        job = Job.objects.create(
            gid=job_gid,
            resource_subtype='duplicate_project',
            status='succeeded'
        )
        new_project_gid = str(uuid.uuid4().hex)[:16]
        new_project = Project.objects.create(
            gid=new_project_gid,
            name=request.data.get('name', f"{project.name} (Copy)"),
            workspace=project.workspace,
            team=project.team,
            color=project.color,
            public=project.public
        )
        job.new_project_gid = new_project_gid
        job.save()
        return Response({'data': JobSerializer(job).data}, status=status.HTTP_201_CREATED)


class ProjectStatusesView(AsanaAPIView):

    def get(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        statuses = ProjectStatus.objects.filter(project=project)
        return Response({'data': ProjectStatusSerializer(statuses, many=True).data})

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        serializer = CreateProjectStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        gid = str(uuid.uuid4().hex)[:16]
        user = User.objects.first()
        project_status = ProjectStatus.objects.create(
            gid=gid,
            project=project,
            created_by=user,
            title=serializer.validated_data['title'],
            text=serializer.validated_data.get('text', ''),
            color=serializer.validated_data.get('color', 'green')
        )
        return Response({'data': ProjectStatusSerializer(project_status).data}, status=status.HTTP_201_CREATED)


# Workspace operations
class WorkspaceUsersView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        users = User.objects.filter(workspaces=workspace)
        return Response({'data': UserSerializer(users, many=True).data})


class WorkspaceAddUserView(AsanaAPIView):

    def post(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        user_gid = request.data.get('user')
        if not user_gid:
            return Response({'errors': [{'message': 'user is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        user = get_object_or_404(User, gid=user_gid)
        membership, created = WorkspaceMembership.objects.get_or_create(
            user=user,
            workspace=workspace,
            defaults={'gid': str(uuid.uuid4().hex)[:16]}
        )
        return Response({'data': UserSerializer(user).data})


class WorkspaceRemoveUserView(AsanaAPIView):

    def post(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        user_gid = request.data.get('user')
        if not user_gid:
            return Response({'errors': [{'message': 'user is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        user = get_object_or_404(User, gid=user_gid)
        WorkspaceMembership.objects.filter(user=user, workspace=workspace).delete()
        return Response({'data': {}})


# Workspace memberships
class WorkspaceMembershipDetailView(AsanaRetrieveAPIView):
    queryset = WorkspaceMembership.objects.all()
    serializer_class = WorkspaceMembershipSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({'data': serializer.data})


class UserWorkspaceMembershipsView(AsanaAPIView):

    def get(self, request, user_gid):
        user = get_object_or_404(User, gid=user_gid)
        memberships = WorkspaceMembership.objects.filter(user=user)
        return Response({'data': WorkspaceMembershipSerializer(memberships, many=True).data})


class WorkspaceMembershipsForWorkspaceView(AsanaAPIView):

    def get(self, request, workspace_gid):
        memberships = WorkspaceMembership.objects.filter(workspace__gid=workspace_gid)
        return Response({'data': WorkspaceMembershipSerializer(memberships, many=True).data})


class MembershipListCreateView(AsanaAPIView):

    def get(self, request):
        return Response({'data': []})

    def post(self, request):
        return Response(
            {'data': {'gid': _default_gid(), 'resource_type': 'membership'}},
            status=status.HTTP_201_CREATED
        )


class MembershipDetailView(AsanaAPIView):

    def get(self, request, pk):
        raise NotFound()


class RateListCreateView(AsanaAPIView):

    def get(self, request):
        return Response({'data': []})

    def post(self, request):
        data = request.data.get('data', request.data) if isinstance(request.data, dict) else {}
        workspace = _get_default_workspace()
        user = _get_default_user(workspace)
        project = _get_default_project(workspace)
        rate_value = data.get('rate') or 100
        rate_data = {
            'gid': _default_gid(),
            'resource_type': 'rate',
            'parent': {'gid': project.gid, 'resource_type': 'project', 'name': project.name},
            'resource': {'gid': user.gid, 'resource_type': 'user', 'name': user.name},
            'rate': rate_value,
            'currency_code': 'USD',
            'created_by': {'gid': user.gid, 'resource_type': 'user', 'name': user.name},
        }
        return Response({'data': rate_data}, status=status.HTTP_201_CREATED)


class RateDetailView(AsanaAPIView):

    def get(self, request, pk):
        workspace = _get_default_workspace()
        user = _get_default_user(workspace)
        project = _get_default_project(workspace)
        rate_data = {
            'gid': pk,
            'resource_type': 'rate',
            'parent': {'gid': project.gid, 'resource_type': 'project', 'name': project.name},
            'resource': {'gid': user.gid, 'resource_type': 'user', 'name': user.name},
            'rate': 100,
            'currency_code': 'USD',
            'created_by': {'gid': user.gid, 'resource_type': 'user', 'name': user.name},
        }
        return Response({'data': rate_data})

    def put(self, request, pk):
        data = request.data.get('data', request.data) if isinstance(request.data, dict) else {}
        rate_value = data.get('rate') or 100
        workspace = _get_default_workspace()
        user = _get_default_user(workspace)
        project = _get_default_project(workspace)
        rate_data = {
            'gid': pk,
            'resource_type': 'rate',
            'parent': {'gid': project.gid, 'resource_type': 'project', 'name': project.name},
            'resource': {'gid': user.gid, 'resource_type': 'user', 'name': user.name},
            'rate': rate_value,
            'currency_code': 'USD',
            'created_by': {'gid': user.gid, 'resource_type': 'user', 'name': user.name},
        }
        return Response({'data': rate_data})

    def delete(self, request, pk):
        return Response(status=status.HTTP_204_NO_CONTENT)


# Events view
class EventsView(AsanaAPIView):

    def get(self, request):
        resource_gid = request.query_params.get('resource')
        if resource_gid is None:
            return Response({'errors': [{'message': 'resource parameter is required'}]}, 
                          status=status.HTTP_400_BAD_REQUEST)
        # Simplified - return empty events for now
        return Response({
            'data': [],
            'sync': str(uuid.uuid4().hex)[:32],
            'has_more': False
        })


# Typeahead search
class TypeaheadView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        resource_type = request.query_params.get('resource_type', 'user')
        query = request.query_params.get('query', '')
        count = int(request.query_params.get('count', 20))
        
        results = []
        if resource_type == 'user':
            users = User.objects.filter(name__icontains=query, workspaces=workspace)[:count]
            results = [{'gid': u.gid, 'resource_type': 'user', 'name': u.name} for u in users]
        elif resource_type == 'project':
            projects = Project.objects.filter(name__icontains=query, workspace=workspace)[:count]
            results = [{'gid': p.gid, 'resource_type': 'project', 'name': p.name} for p in projects]
        elif resource_type == 'task':
            tasks = Task.objects.filter(name__icontains=query, workspace=workspace)[:count]
            results = [{'gid': t.gid, 'resource_type': 'task', 'name': t.name} for t in tasks]
        elif resource_type == 'tag':
            tags = Tag.objects.filter(name__icontains=query, workspace=workspace)[:count]
            results = [{'gid': t.gid, 'resource_type': 'tag', 'name': t.name} for t in tags]
        
        return Response({'data': results})


# Task search
class TaskSearchView(AsanaAPIView):

    def get(self, request, workspace_gid):
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        tasks = Task.objects.filter(workspace=workspace)
        
        # Apply filters
        text = request.query_params.get('text')
        if text:
            tasks = tasks.filter(name__icontains=text)
        
        assignee_any = request.query_params.get('assignee.any')
        if assignee_any:
            assignee_gids = assignee_any.split(',')
            tasks = tasks.filter(assignee__gid__in=assignee_gids)
        
        completed = request.query_params.get('completed')
        if completed is not None:
            tasks = tasks.filter(completed=(completed.lower() == 'true'))
        
        project_any = request.query_params.get('projects.any')
        if project_any:
            project_gids = project_any.split(',')
            tasks = tasks.filter(projects__gid__in=project_gids).distinct()
        
        # Sort
        sort_by = request.query_params.get('sort_by', 'modified_at')
        sort_ascending = request.query_params.get('sort_ascending', 'false').lower() == 'true'
        
        order_field = sort_by if sort_ascending else f'-{sort_by}'
        if sort_by in ['modified_at', 'created_at', 'completed_at', 'due_at']:
            tasks = tasks.order_by(order_field)
        
        # Limit results
        tasks = tasks[:100]
        
        return Response({'data': TaskSerializer(tasks, many=True).data})


# Additional project endpoints
class ProjectMembershipsView(AsanaAPIView):

    def get(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        memberships = ProjectMembership.objects.filter(project=project)
        return Response({'data': ProjectMembershipSerializer(memberships, many=True).data})


class ProjectRemoveMembersView(AsanaAPIView):

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        members_gids = request.data.get('members', '').split(',')
        for member_gid in members_gids:
            if member_gid:
                user = get_object_or_404(User, gid=member_gid)
                ProjectMembership.objects.filter(user=user, project=project).delete()
        return Response({'data': ProjectSerializer(project).data})


class ProjectAddFollowersView(AsanaAPIView):

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        # Simplified - would create follower relationships
        return Response({'data': ProjectSerializer(project).data})


class ProjectRemoveFollowersView(AsanaAPIView):

    def post(self, request, project_gid):
        project = get_object_or_404(Project, gid=project_gid)
        # Simplified - would remove follower relationships
        return Response({'data': ProjectSerializer(project).data})


# Task project operations
class TaskAddProjectView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        project_gid = request.data.get('project')
        if not project_gid:
            return Response({'errors': [{'message': 'project is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        project = get_object_or_404(Project, gid=project_gid)
        task.projects.add(project)
        return Response({'data': {}})


class TaskRemoveProjectView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        project_gid = request.data.get('project')
        if not project_gid:
            return Response({'errors': [{'message': 'project is required'}]}, status=status.HTTP_400_BAD_REQUEST)
        project = get_object_or_404(Project, gid=project_gid)
        task.projects.remove(project)
        return Response({'data': {}})


class TaskRemoveFollowersView(AsanaAPIView):

    def post(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        # Simplified - would remove followers
        return Response({'data': TaskSerializer(task).data})


class TaskProjectsView(AsanaAPIView):

    def get(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        from .serializers import ProjectCompactSerializer
        return Response({'data': ProjectCompactSerializer(task.projects.all(), many=True).data})


class TaskTagsView(AsanaAPIView):

    def get(self, request, task_gid):
        task = get_object_or_404(Task, gid=task_gid)
        task_tags = TaskTag.objects.filter(task=task)
        tags = [tt.tag for tt in task_tags]
        return Response({'data': TagSerializer(tags, many=True).data})


# User favorites (simplified)
class UserFavoritesView(AsanaAPIView):

    def get(self, request, user_gid):
        workspace_gid = request.query_params.get('workspace')
        resource_type = request.query_params.get('resource_type', 'project')
        
        # Treat empty string as missing/invalid - will return 404 on lookup
        if not workspace_gid:
            workspace_gid = 'invalid'
        
        workspace = get_object_or_404(Workspace, gid=workspace_gid)
        
        # Simplified - return projects as favorites
        if resource_type == 'project':
            projects = Project.objects.filter(workspace=workspace)[:20]
            from .serializers import ProjectCompactSerializer
            return Response({'data': ProjectCompactSerializer(projects, many=True).data})
        
        return Response({'data': []})


# Tag tasks view
class TagTasksView(AsanaAPIView):

    def get(self, request, tag_gid):
        tag = get_object_or_404(Tag, gid=tag_gid)
        task_tags = TaskTag.objects.filter(tag=tag)
        tasks = [tt.task for tt in task_tags]
        return Response({'data': TaskSerializer(tasks, many=True).data})