from django.urls import path
from . import views

urlpatterns = [
    # Users
    path('users', views.UserListCreateView.as_view(), name='users-list-create'),
    path('users/me', views.UserMeView.as_view(), name='user-me'),
    path('users/<str:pk>', views.UserDetailView.as_view(), name='users-detail'),
    path('users/<str:user_gid>/favorites', views.UserFavoritesView.as_view(), name='user-favorites'),
    path('users/<str:user_gid>/teams', views.UserWorkspaceMembershipsView.as_view(), name='user-teams'),
    path('users/<str:user_gid>/user_task_list', views.UserTaskListForUserView.as_view(), name='user-task-list'),
    path('users/<str:user_gid>/workspace_memberships', views.UserWorkspaceMembershipsView.as_view(), name='user-workspace-memberships'),

    # Workspaces and sub-resources
    path('workspaces', views.WorkspaceListCreateView.as_view(), name='workspaces-list-create'),
    path('workspaces/<str:pk>', views.WorkspaceDetailView.as_view(), name='workspaces-detail'),
    path('workspaces/<str:workspace_gid>/teams', views.WorkspaceTeamsView.as_view(), name='workspace-teams'),
    path('workspaces/<str:workspace_gid>/projects', views.WorkspaceProjectsView.as_view(), name='workspace-projects'),
    path('workspaces/<str:workspace_gid>/tasks', views.WorkspaceTasksView.as_view(), name='workspace-tasks'),
    path('workspaces/<str:workspace_gid>/tasks/search', views.TaskSearchView.as_view(), name='workspace-tasks-search'),
    path('workspaces/<str:workspace_gid>/tags', views.WorkspaceTagsView.as_view(), name='workspace-tags'),
    path('workspaces/<str:workspace_gid>/users', views.WorkspaceUsersView.as_view(), name='workspace-users'),
    path('workspaces/<str:workspace_gid>/workspace_memberships', views.WorkspaceMembershipsForWorkspaceView.as_view(), name='workspace-memberships-list'),
    path('workspaces/<str:workspace_gid>/addUser', views.WorkspaceAddUserView.as_view(), name='workspace-add-user'),
    path('workspaces/<str:workspace_gid>/removeUser', views.WorkspaceRemoveUserView.as_view(), name='workspace-remove-user'),
    path('workspaces/<str:workspace_gid>/typeahead', views.TypeaheadView.as_view(), name='workspace-typeahead'),

    # Teams
    path('teams', views.TeamListCreateView.as_view(), name='teams-list-create'),
    path('teams/<str:pk>', views.TeamDetailView.as_view(), name='teams-detail'),
    path('teams/<str:team_gid>/projects', views.TeamProjectsView.as_view(), name='team-projects'),
    path('teams/<str:team_gid>/users', views.TeamUsersView.as_view(), name='team-users'),
    path('teams/<str:team_gid>/addUser', views.TeamAddUserView.as_view(), name='team-add-user'),
    path('teams/<str:team_gid>/removeUser', views.TeamRemoveUserView.as_view(), name='team-remove-user'),

    # Projects
    path('projects', views.ProjectListCreateView.as_view(), name='projects-list-create'),
    path('projects/<str:pk>', views.ProjectDetailView.as_view(), name='projects-detail'),
    path('projects/<str:project_gid>/tasks', views.ProjectTasksView.as_view(), name='project-tasks'),
    path('projects/<str:project_gid>/sections', views.ProjectSectionsView.as_view(), name='project-sections'),
    path('projects/<str:project_gid>/project_statuses', views.ProjectStatusesView.as_view(), name='project-statuses-list'),
    path('projects/<str:project_gid>/project_briefs', views.ProjectBriefsView.as_view(), name='project-briefs'),
    path('projects/<str:project_gid>/project_memberships', views.ProjectMembershipsView.as_view(), name='project-memberships'),
    path('projects/<str:project_gid>/addMembers', views.ProjectAddMembersView.as_view(), name='project-add-members'),
    path('projects/<str:project_gid>/removeMembers', views.ProjectRemoveMembersView.as_view(), name='project-remove-members'),
    path('projects/<str:project_gid>/addFollowers', views.ProjectAddFollowersView.as_view(), name='project-add-followers'),
    path('projects/<str:project_gid>/removeFollowers', views.ProjectRemoveFollowersView.as_view(), name='project-remove-followers'),
    path('projects/<str:project_gid>/duplicate', views.ProjectDuplicateView.as_view(), name='project-duplicate'),

    # Tasks
    path('tasks', views.TaskListCreateView.as_view(), name='tasks-list-create'),
    path('tasks/<str:pk>', views.TaskDetailView.as_view(), name='tasks-detail'),
    path('tasks/<str:task_gid>/subtasks', views.TaskSubtasksView.as_view(), name='task-subtasks'),
    path('tasks/<str:task_gid>/stories', views.TaskStoriesView.as_view(), name='task-stories'),
    path('tasks/<str:task_gid>/projects', views.TaskProjectsView.as_view(), name='task-projects'),
    path('tasks/<str:task_gid>/tags', views.TaskTagsView.as_view(), name='task-tags'),
    path('tasks/<str:task_gid>/time_tracking_entries', views.TaskTimeTrackingEntriesView.as_view(), name='task-time-entries'),
    path('tasks/<str:task_gid>/dependencies', views.TaskDependenciesView.as_view(), name='task-dependencies'),
    path('tasks/<str:task_gid>/dependents', views.TaskDependentsView.as_view(), name='task-dependents'),
    path('tasks/<str:task_gid>/duplicate', views.TaskDuplicateView.as_view(), name='task-duplicate'),
    path('tasks/<str:task_gid>/addFollowers', views.TaskAddFollowersView.as_view(), name='task-add-followers'),
    path('tasks/<str:task_gid>/removeFollowers', views.TaskRemoveFollowersView.as_view(), name='task-remove-followers'),
    path('tasks/<str:task_gid>/addTag', views.TaskAddTagView.as_view(), name='task-add-tag'),
    path('tasks/<str:task_gid>/removeTag', views.TaskRemoveTagView.as_view(), name='task-remove-tag'),
    path('tasks/<str:task_gid>/addProject', views.TaskAddProjectView.as_view(), name='task-add-project'),
    path('tasks/<str:task_gid>/removeProject', views.TaskRemoveProjectView.as_view(), name='task-remove-project'),

    # Sections
    path('sections', views.SectionListCreateView.as_view(), name='sections-list-create'),
    path('sections/<str:pk>', views.SectionDetailView.as_view(), name='sections-detail'),
    path('sections/<str:section_gid>/tasks', views.SectionTasksView.as_view(), name='section-tasks'),

    # Tags
    path('tags', views.TagListCreateView.as_view(), name='tags-list-create'),
    path('tags/<str:pk>', views.TagDetailView.as_view(), name='tags-detail'),
    path('tags/<str:tag_gid>/tasks', views.TagTasksView.as_view(), name='tag-tasks'),

    # Stories
    path('stories', views.StoryListCreateView.as_view(), name='stories-list-create'),
    path('stories/<str:pk>', views.StoryDetailView.as_view(), name='stories-detail'),

    # Attachments
    path('attachments', views.AttachmentListCreateView.as_view(), name='attachments-list-create'),
    path('attachments/<str:pk>', views.AttachmentDetailView.as_view(), name='attachments-detail'),

    # Custom fields
    path('custom_fields', views.CustomFieldListCreateView.as_view(), name='custom-fields-list-create'),
    path('custom_fields/<str:pk>', views.CustomFieldDetailView.as_view(), name='custom-fields-detail'),

    # Project statuses
    path('project_statuses', views.ProjectStatusListCreateView.as_view(), name='project-statuses-list-create'),
    path('project_statuses/<str:pk>', views.ProjectStatusDetailView.as_view(), name='project-statuses-detail'),

    # Webhooks
    path('webhooks', views.WebhookListCreateView.as_view(), name='webhooks-list-create'),
    path('webhooks/<str:pk>', views.WebhookDetailView.as_view(), name='webhooks-detail'),

    # Memberships
    path('memberships', views.MembershipListCreateView.as_view(), name='memberships-list-create'),
    path('memberships/<str:pk>', views.MembershipDetailView.as_view(), name='memberships-detail'),

    # Allocations
    path('allocations', views.AllocationListCreateView.as_view(), name='allocations-list-create'),
    path('allocations/<str:pk>', views.AllocationDetailView.as_view(), name='allocations-detail'),

    # Portfolios
    path('portfolios', views.PortfolioListCreateView.as_view(), name='portfolios-list-create'),
    path('portfolios/<str:pk>', views.PortfolioDetailView.as_view(), name='portfolios-detail'),
    path('portfolios/<str:portfolio_gid>/items', views.PortfolioItemsView.as_view(), name='portfolio-items'),
    path('portfolio_memberships', views.PortfolioMembershipsView.as_view(), name='portfolio-memberships'),

    # Goals
    path('goals', views.GoalListCreateView.as_view(), name='goals-list-create'),
    path('goals/<str:pk>', views.GoalDetailView.as_view(), name='goals-detail'),

    # Time periods
    path('time_periods', views.TimePeriodListView.as_view(), name='time-periods-list'),
    path('time_periods/<str:pk>', views.TimePeriodDetailView.as_view(), name='time-periods-detail'),

    # Budgets
    path('budgets', views.BudgetListCreateView.as_view(), name='budgets-list-create'),
    path('budgets/<str:pk>', views.BudgetDetailView.as_view(), name='budgets-detail'),

    # Rates
    path('rates', views.RateListCreateView.as_view(), name='rates-list-create'),
    path('rates/<str:pk>', views.RateDetailView.as_view(), name='rates-detail'),

    # Time tracking entries
    path('time_tracking_entries', views.TimeTrackingEntryListCreateView.as_view(), name='time-entries-list-create'),
    path('time_tracking_entries/<str:pk>', views.TimeTrackingEntryDetailView.as_view(), name='time-entries-detail'),

    # Team memberships
    path('team_memberships', views.TeamMembershipListView.as_view(), name='team-memberships-list'),
    path('team_memberships/<str:pk>', views.TeamMembershipDetailView.as_view(), name='team-memberships-detail'),

    # Status updates
    path('status_updates', views.StatusUpdateListCreateView.as_view(), name='status-updates-list-create'),
    path('status_updates/<str:pk>', views.StatusUpdateDetailView.as_view(), name='status-updates-detail'),

    # Project templates
    path('project_templates', views.ProjectTemplateListView.as_view(), name='project-templates-list'),
    path('project_templates/<str:pk>', views.ProjectTemplateDetailView.as_view(), name='project-templates-detail'),
    path('project_templates/<str:project_template_gid>/instantiateProject', views.ProjectTemplateInstantiateView.as_view(), name='project-template-instantiate'),

    # Task templates
    path('task_templates', views.TaskTemplateListView.as_view(), name='task-templates-list'),
    path('task_templates/<str:pk>', views.TaskTemplateDetailView.as_view(), name='task-templates-detail'),

    # Project briefs
    path('project_briefs/<str:pk>', views.ProjectBriefDetailView.as_view(), name='project-briefs-detail'),

    # User task lists
    path('user_task_lists/<str:pk>', views.UserTaskListDetailView.as_view(), name='user-task-lists-detail'),
    path('user_task_lists/<str:user_task_list_gid>/tasks', views.UserTaskListTasksView.as_view(), name='user-task-list-tasks'),

    # Jobs
    path('jobs/<str:pk>', views.JobDetailView.as_view(), name='jobs-detail'),

    # Events
    path('events', views.EventsView.as_view(), name='events'),

    # Workspace memberships
    path('workspace_memberships/<str:pk>', views.WorkspaceMembershipDetailView.as_view(), name='workspace-memberships-detail'),
]