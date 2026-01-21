from rest_framework import serializers
from .models import (
    User, Workspace, Team, Project, Task, Section, Tag,
    ProjectMembership, WorkspaceMembership, Story, Attachment,
    CustomField, CustomFieldValue, ProjectStatus, Event, Webhook,
    Allocation, Portfolio, PortfolioMembership, Goal, TimePeriod,
    Budget, TimeTrackingEntry, TeamMembership, StatusUpdate,
    ProjectTemplate, TaskTemplate, ProjectBrief, UserTaskList, Job
)


class UserCompactSerializer(serializers.ModelSerializer):
    """Compact user serializer for nested relationships"""
    class Meta:
        model = User
        fields = ['gid', 'resource_type', 'name']


class UserSerializer(serializers.ModelSerializer):
    """Full user serializer"""
    photo = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'gid', 'resource_type', 'name', 'email', 'photo',
            'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']

    def get_photo(self, obj):
        """Return photo URLs in the format expected by Asana API"""
        return obj.photo if obj.photo else None


class WorkspaceCompactSerializer(serializers.ModelSerializer):
    """Compact workspace serializer for nested relationships"""
    class Meta:
        model = Workspace
        fields = ['gid', 'resource_type', 'name']


class WorkspaceSerializer(serializers.ModelSerializer):
    """Full workspace serializer"""
    class Meta:
        model = Workspace
        fields = [
            'gid', 'resource_type', 'name', 'email_domains', 'is_organization',
            'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class TeamCompactSerializer(serializers.ModelSerializer):
    """Compact team serializer"""
    organization = WorkspaceCompactSerializer(read_only=True)

    class Meta:
        model = Team
        fields = ['gid', 'resource_type', 'name', 'organization']


class TeamSerializer(serializers.ModelSerializer):
    """Full team serializer"""
    organization = WorkspaceCompactSerializer(read_only=True)

    class Meta:
        model = Team
        fields = [
            'gid', 'resource_type', 'name', 'description', 'html_description',
            'organization', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class ProjectCompactSerializer(serializers.ModelSerializer):
    """Compact project serializer for nested relationships"""
    class Meta:
        model = Project
        fields = ['gid', 'resource_type', 'name']


class ProjectSerializer(serializers.ModelSerializer):
    """Full project serializer"""
    workspace = WorkspaceCompactSerializer(read_only=True)
    owner = UserCompactSerializer(read_only=True)
    team = TeamCompactSerializer(read_only=True)
    current_status = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            'gid', 'resource_type', 'name', 'archived', 'color', 'notes', 'html_notes',
            'created_at', 'modified_at', 'due_on', 'due_at', 'start_on', 'default_view',
            'public', 'workspace', 'owner', 'team', 'current_status'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']

    def get_current_status(self, obj):
        """Return current status in Asana format"""
        if obj.current_status_text or obj.current_status_color:
            return {
                'gid': f"status_{obj.gid}",
                'resource_type': 'project_status',
                'title': 'Current Status',
                'text': obj.current_status_text or '',
                'color': obj.current_status_color or 'green',
                'created_at': obj.created_at.isoformat(),
                'created_by': None,
                'modified_at': obj.modified_at.isoformat(),
            }
        return None


class TaskCompactSerializer(serializers.ModelSerializer):
    """Compact task serializer for nested relationships"""
    class Meta:
        model = Task
        fields = ['gid', 'resource_type', 'name']


class TaskSerializer(serializers.ModelSerializer):
    """Full task serializer"""
    assignee = UserCompactSerializer(read_only=True)
    created_by = UserCompactSerializer(read_only=True)
    completed_by = UserCompactSerializer(read_only=True)
    parent = TaskCompactSerializer(read_only=True)
    workspace = WorkspaceCompactSerializer(read_only=True)
    projects = ProjectCompactSerializer(many=True, read_only=True)
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'gid', 'resource_type', 'name', 'resource_subtype', 'approval_status',
            'completed', 'notes', 'html_notes', 'created_at', 'modified_at',
            'completed_at', 'due_on', 'due_at', 'start_on', 'start_at',
            'assignee', 'created_by', 'completed_by', 'parent', 'workspace',
            'projects', 'liked', 'num_likes', 'num_subtasks', 'tags'
        ]
        read_only_fields = [
            'gid', 'resource_type', 'created_at', 'modified_at', 'completed_at',
            'created_by', 'completed_by', 'num_likes', 'num_subtasks'
        ]

    def get_tags(self, obj):
        """Get tags associated with this task"""
        from .models import TaskTag
        task_tags = TaskTag.objects.filter(task=obj).select_related('tag')
        tags_data = []
        for task_tag in task_tags:
            tag = task_tag.tag
            tags_data.append({
                'gid': tag.gid,
                'resource_type': tag.resource_type,
                'name': tag.name,
                'color': tag.color
            })
        return tags_data


class SectionCompactSerializer(serializers.ModelSerializer):
    """Compact section serializer"""
    class Meta:
        model = Section
        fields = ['gid', 'resource_type', 'name']


class SectionSerializer(serializers.ModelSerializer):
    """Full section serializer"""
    project = ProjectCompactSerializer(read_only=True)

    class Meta:
        model = Section
        fields = [
            'gid', 'resource_type', 'name', 'project',
            'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class TagSerializer(serializers.ModelSerializer):
    """Tag serializer"""
    workspace = WorkspaceCompactSerializer(read_only=True)

    class Meta:
        model = Tag
        fields = [
            'gid', 'resource_type', 'name', 'color', 'workspace',
            'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class ProjectMembershipSerializer(serializers.ModelSerializer):
    """Project membership serializer"""
    user = UserCompactSerializer(read_only=True)
    project = ProjectCompactSerializer(read_only=True)

    class Meta:
        model = ProjectMembership
        fields = [
            'gid', 'resource_type', 'user', 'project'
        ]
        read_only_fields = ['gid', 'resource_type']


class WorkspaceMembershipSerializer(serializers.ModelSerializer):
    """Workspace membership serializer"""
    user = UserCompactSerializer(read_only=True)
    workspace = WorkspaceCompactSerializer(read_only=True)

    class Meta:
        model = WorkspaceMembership
        fields = [
            'gid', 'resource_type', 'user', 'workspace'
        ]
        read_only_fields = ['gid', 'resource_type']


# Request serializers for creating/updating resources
class CreateUserSerializer(serializers.ModelSerializer):
    """Serializer for creating users"""
    class Meta:
        model = User
        fields = ['name', 'email']
        extra_kwargs = {
            'name': {'required': True},
            'email': {'required': True},
        }


class CreateWorkspaceSerializer(serializers.ModelSerializer):
    """Serializer for creating workspaces"""
    class Meta:
        model = Workspace
        fields = ['name', 'is_organization', 'email_domains']
        extra_kwargs = {
            'name': {'required': True},
        }


class CreateTeamSerializer(serializers.ModelSerializer):
    """Serializer for creating teams"""
    organization = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Team
        fields = ['name', 'description', 'organization']
        extra_kwargs = {
            'name': {'required': False},
            'organization': {'required': False},
        }


class CreateProjectSerializer(serializers.ModelSerializer):
    """Serializer for creating projects"""
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Project
        fields = [
            'name', 'workspace', 'team', 'owner', 'color', 'notes',
            'due_on', 'start_on', 'public', 'default_view'
        ]
        extra_kwargs = {
            'name': {'required': False},
            'workspace': {'required': False},
        }


class CreateTaskSerializer(serializers.ModelSerializer):
    """Serializer for creating tasks"""
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)
    projects = serializers.ListField(child=serializers.CharField(), required=False)

    class Meta:
        model = Task
        fields = [
            'name', 'notes', 'assignee', 'workspace', 'projects',
            'due_on', 'start_on', 'resource_subtype'
        ]
        extra_kwargs = {
            'name': {'required': False},
            'workspace': {'required': False},
        }


class CreateTagSerializer(serializers.ModelSerializer):
    """Serializer for creating tags"""
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Tag
        fields = ['name', 'color', 'workspace']
        extra_kwargs = {
            'name': {'required': False},
            'workspace': {'required': False},
        }


class AddProjectMembersSerializer(serializers.Serializer):
    """Serializer for adding project members"""
    members = serializers.ListField(child=serializers.CharField(), required=True)

    def validate_members(self, value):
        """Validate that members exist"""
        from .models import User
        for member_gid in value:
            if member_gid != 'me':  # 'me' is a special identifier
                try:
                    User.objects.get(gid=member_gid)
                except User.DoesNotExist:
                    raise serializers.ValidationError(f"User with gid {member_gid} does not exist")
        return value


class AddTaskFollowersSerializer(serializers.Serializer):
    """Serializer for adding task followers"""
    followers = serializers.ListField(child=serializers.CharField(), required=True)

    def validate_followers(self, value):
        """Validate that followers exist"""
        from .models import User
        for follower_gid in value:
            if follower_gid != 'me':  # 'me' is a special identifier
                try:
                    User.objects.get(gid=follower_gid)
                except User.DoesNotExist:
                    raise serializers.ValidationError(f"User with gid {follower_gid} does not exist")
        return value


# New serializers for additional Asana API entities

class StorySerializer(serializers.ModelSerializer):
    """Story serializer"""
    created_by = UserCompactSerializer(read_only=True)

    class Meta:
        model = Story
        fields = [
            'gid', 'resource_type', 'resource_subtype', 'text', 'html_text',
            'created_by', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class AttachmentSerializer(serializers.ModelSerializer):
    """Attachment serializer"""
    created_by = UserCompactSerializer(read_only=True)

    class Meta:
        model = Attachment
        fields = [
            'gid', 'resource_type', 'name', 'resource_subtype', 'size',
            'download_url', 'view_url', 'permanent_url', 'created_by',
            'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class CustomFieldSerializer(serializers.ModelSerializer):
    """Custom field serializer"""
    created_by = UserCompactSerializer(read_only=True)
    enum_options = serializers.SerializerMethodField()

    class Meta:
        model = CustomField
        fields = [
            'gid', 'resource_type', 'name', 'resource_subtype', 'type',
            'description', 'enum_options', 'created_by', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']

    def get_enum_options(self, obj):
        """Return enum options in Asana format"""
        if obj.enum_options:
            return obj.enum_options
        return []


class CustomFieldValueSerializer(serializers.ModelSerializer):
    """Custom field value serializer"""
    custom_field = CustomFieldSerializer(read_only=True)

    class Meta:
        model = CustomFieldValue
        fields = ['custom_field', 'text_value', 'number_value', 'date_value', 'enum_value']


class ProjectStatusSerializer(serializers.ModelSerializer):
    """Project status serializer"""
    created_by = UserCompactSerializer(read_only=True)

    class Meta:
        model = ProjectStatus
        fields = [
            'gid', 'resource_type', 'title', 'text', 'html_text', 'color',
            'created_by', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class EventSerializer(serializers.ModelSerializer):
    """Event serializer"""
    user = UserCompactSerializer(read_only=True)

    class Meta:
        model = Event
        fields = [
            'gid', 'resource_type', 'action', 'resource', 'change', 'parent',
            'user', 'created_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at']


class WebhookSerializer(serializers.ModelSerializer):
    """Webhook serializer"""
    created_by = UserCompactSerializer(read_only=True)

    class Meta:
        model = Webhook
        fields = [
            'gid', 'resource_type', 'callback_url', 'method', 'filters',
            'active', 'created_by', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class AllocationSerializer(serializers.ModelSerializer):
    """Allocation serializer"""
    workspace = WorkspaceCompactSerializer(read_only=True)

    class Meta:
        model = Allocation
        fields = [
            'gid', 'resource_type', 'resource', 'work_object',
            'effort_value', 'effort_unit', 'start_on', 'end_on',
            'workspace', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


# Create serializers for new models

class CreateStorySerializer(serializers.ModelSerializer):
    """Serializer for creating stories"""
    task = serializers.CharField(write_only=True)

    class Meta:
        model = Story
        fields = ['text', 'resource_subtype', 'task']
        extra_kwargs = {
            'text': {'required': True},
            'task': {'required': True},
        }


class CreateAttachmentSerializer(serializers.ModelSerializer):
    """Serializer for creating attachments"""
    task = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Attachment
        fields = ['name', 'resource_subtype', 'download_url', 'task']
        extra_kwargs = {
            'name': {'required': False},
            'task': {'required': False},
        }


class CreateCustomFieldSerializer(serializers.ModelSerializer):
    """Serializer for creating custom fields"""
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = CustomField
        fields = ['name', 'resource_subtype', 'description', 'workspace', 'enum_options']
        extra_kwargs = {
            'name': {'required': False},
            'workspace': {'required': False},
        }


class CreateProjectStatusSerializer(serializers.ModelSerializer):
    """Serializer for creating project statuses"""
    project = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = ProjectStatus
        fields = ['title', 'text', 'color', 'project']
        extra_kwargs = {
            'title': {'required': False},
            'project': {'required': False},
        }


class CreateWebhookSerializer(serializers.ModelSerializer):
    """Serializer for creating webhooks"""
    workspace = serializers.CharField(write_only=True)

    class Meta:
        model = Webhook
        fields = ['callback_url', 'filters', 'workspace']
        extra_kwargs = {
            'callback_url': {'required': True},
            'workspace': {'required': True},
        }


class CreateAllocationSerializer(serializers.ModelSerializer):
    """Serializer for creating allocations"""
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Allocation
        fields = [
            'resource', 'work_object', 'effort_value', 'effort_unit',
            'start_on', 'end_on', 'workspace'
        ]
        extra_kwargs = {
            'resource': {'required': False},
            'work_object': {'required': False},
            'effort_value': {'required': False},
            'effort_unit': {'required': False},
            'start_on': {'required': False},
            'workspace': {'required': False},
        }


# Portfolio serializers
class PortfolioCompactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Portfolio
        fields = ['gid', 'resource_type', 'name']


class PortfolioSerializer(serializers.ModelSerializer):
    workspace = WorkspaceCompactSerializer(read_only=True)
    owner = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = Portfolio
        fields = [
            'gid', 'resource_type', 'name', 'color', 'archived', 'public',
            'due_on', 'start_on', 'workspace', 'owner', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class CreatePortfolioSerializer(serializers.ModelSerializer):
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = Portfolio
        fields = ['name', 'color', 'public', 'workspace']
        extra_kwargs = {'name': {'required': False}, 'workspace': {'required': False}}


class PortfolioMembershipSerializer(serializers.ModelSerializer):
    user = UserCompactSerializer(read_only=True)
    portfolio = PortfolioCompactSerializer(read_only=True)
    
    class Meta:
        model = PortfolioMembership
        fields = ['gid', 'resource_type', 'user', 'portfolio']
        read_only_fields = ['gid', 'resource_type']


# Goal serializers
class GoalCompactSerializer(serializers.ModelSerializer):
    owner = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = Goal
        fields = ['gid', 'resource_type', 'name', 'owner']


class GoalSerializer(serializers.ModelSerializer):
    workspace = WorkspaceCompactSerializer(read_only=True)
    team = TeamCompactSerializer(read_only=True)
    owner = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = Goal
        fields = [
            'gid', 'resource_type', 'name', 'notes', 'html_notes',
            'due_on', 'start_on', 'status', 'workspace', 'team', 'owner',
            'is_workspace_level', 'liked', 'num_likes', 'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class CreateGoalSerializer(serializers.ModelSerializer):
    workspace = serializers.CharField(write_only=True, required=False, allow_blank=True)
    team = serializers.CharField(required=False, allow_null=True)
    owner = serializers.CharField(required=False, allow_null=True)
    
    class Meta:
        model = Goal
        fields = ['name', 'notes', 'due_on', 'start_on', 'workspace', 'team', 'owner']
        extra_kwargs = {'name': {'required': False}, 'workspace': {'required': False}}


# Time period serializers
class TimePeriodSerializer(serializers.ModelSerializer):
    parent = serializers.SerializerMethodField()
    
    class Meta:
        model = TimePeriod
        fields = ['gid', 'resource_type', 'period', 'start_on', 'end_on', 'display_name', 'parent']
        read_only_fields = ['gid', 'resource_type']
    
    def get_parent(self, obj):
        if obj.parent:
            return {'gid': obj.parent.gid, 'resource_type': obj.parent.resource_type}
        return None


# Budget serializers
class BudgetSerializer(serializers.ModelSerializer):
    parent = ProjectCompactSerializer(read_only=True)
    
    class Meta:
        model = Budget
        fields = ['gid', 'resource_type', 'budget_type', 'estimate', 'actual', 'total', 'parent']
        read_only_fields = ['gid', 'resource_type']


class CreateBudgetSerializer(serializers.ModelSerializer):
    parent = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = Budget
        fields = ['budget_type', 'estimate', 'actual', 'total', 'parent']
        extra_kwargs = {'budget_type': {'required': False}, 'parent': {'required': False}}


# Time tracking serializers
class TimeTrackingEntrySerializer(serializers.ModelSerializer):
    task = TaskCompactSerializer(read_only=True)
    created_by = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = TimeTrackingEntry
        fields = ['gid', 'resource_type', 'duration_minutes', 'entered_on', 'task', 'created_by', 'created_at']
        read_only_fields = ['gid', 'resource_type', 'created_at']


class CreateTimeTrackingEntrySerializer(serializers.ModelSerializer):
    task = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = TimeTrackingEntry
        fields = ['duration_minutes', 'entered_on', 'task']
        extra_kwargs = {'duration_minutes': {'required': False}}


# Team membership serializers
class TeamMembershipSerializer(serializers.ModelSerializer):
    user = UserCompactSerializer(read_only=True)
    team = TeamCompactSerializer(read_only=True)
    
    class Meta:
        model = TeamMembership
        fields = ['gid', 'resource_type', 'user', 'team', 'is_admin', 'is_guest']
        read_only_fields = ['gid', 'resource_type']


# Status update serializers
class StatusUpdateSerializer(serializers.ModelSerializer):
    created_by = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = StatusUpdate
        fields = [
            'gid', 'resource_type', 'title', 'text', 'html_text', 'status_type',
            'parent_gid', 'parent_type', 'created_by', 'liked', 'num_likes',
            'created_at', 'modified_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at', 'modified_at']


class CreateStatusUpdateSerializer(serializers.ModelSerializer):
    parent = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = StatusUpdate
        fields = ['title', 'text', 'html_text', 'status_type', 'parent']
        extra_kwargs = {
            'title': {'required': False},
            'text': {'required': False},
            'status_type': {'required': False},
            'parent': {'required': False}
        }


# Project template serializers
class ProjectTemplateSerializer(serializers.ModelSerializer):
    team = TeamCompactSerializer(read_only=True)
    owner = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = ProjectTemplate
        fields = [
            'gid', 'resource_type', 'name', 'description', 'html_description',
            'public', 'color', 'team', 'owner', 'created_at'
        ]
        read_only_fields = ['gid', 'resource_type', 'created_at']


# Task template serializers  
class TaskTemplateSerializer(serializers.ModelSerializer):
    project = ProjectCompactSerializer(read_only=True)
    created_by = UserCompactSerializer(read_only=True)
    
    class Meta:
        model = TaskTemplate
        fields = ['gid', 'resource_type', 'name', 'project', 'created_by', 'created_at']
        read_only_fields = ['gid', 'resource_type', 'created_at']


# Project brief serializers
class ProjectBriefSerializer(serializers.ModelSerializer):
    project = ProjectCompactSerializer(read_only=True)
    
    class Meta:
        model = ProjectBrief
        fields = ['gid', 'resource_type', 'title', 'text', 'html_text', 'project']
        read_only_fields = ['gid', 'resource_type']


class CreateProjectBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectBrief
        fields = ['title', 'text', 'html_text']
        extra_kwargs = {'title': {'required': True}}


# User task list serializers
class UserTaskListSerializer(serializers.ModelSerializer):
    owner = UserCompactSerializer(read_only=True)
    workspace = WorkspaceCompactSerializer(read_only=True)
    
    class Meta:
        model = UserTaskList
        fields = ['gid', 'resource_type', 'name', 'owner', 'workspace']
        read_only_fields = ['gid', 'resource_type']


# Job serializers
class JobSerializer(serializers.ModelSerializer):
    new_project = serializers.SerializerMethodField()
    new_task = serializers.SerializerMethodField()
    
    class Meta:
        model = Job
        fields = ['gid', 'resource_type', 'resource_subtype', 'status', 'new_project', 'new_task']
        read_only_fields = ['gid', 'resource_type']
    
    def get_new_project(self, obj):
        if obj.new_project_gid:
            try:
                project = Project.objects.get(gid=obj.new_project_gid)
                return {'gid': project.gid, 'name': project.name}
            except Project.DoesNotExist:
                pass
        return None
    
    def get_new_task(self, obj):
        if obj.new_task_gid:
            try:
                task = Task.objects.get(gid=obj.new_task_gid)
                return {'gid': task.gid, 'name': task.name}
            except Task.DoesNotExist:
                pass
        return None