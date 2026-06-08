from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectMember, ProjectRole
from app.models.task import Task, TaskStatus
from app.services.auth_service import hash_password


async def seed_test_data(db: AsyncSession) -> dict:
    from app.models.user import User

    owner = User(
        username="alice",
        email="alice@test.com",
        hashed_password=hash_password("password123"),
        full_name="Alice Owner",
    )
    member = User(
        username="bob",
        email="bob@test.com",
        hashed_password=hash_password("password123"),
        full_name="Bob Member",
    )
    viewer = User(
        username="charlie",
        email="charlie@test.com",
        hashed_password=hash_password("password123"),
        full_name="Charlie Viewer",
    )
    db.add_all([owner, member, viewer])
    await db.flush()

    project = Project(name="Main Project", description="Test project", owner_id=owner.id)
    db.add(project)
    await db.flush()

    pm_owner = ProjectMember(project_id=project.id, user_id=owner.id, role=ProjectRole.owner)
    pm_member = ProjectMember(project_id=project.id, user_id=member.id, role=ProjectRole.member)
    pm_viewer = ProjectMember(project_id=project.id, user_id=viewer.id, role=ProjectRole.viewer)
    db.add_all([pm_owner, pm_member, pm_viewer])

    from app.models.category import Category

    cat_bug = Category(name="Bug", color="#EF4444", project_id=project.id)
    cat_feature = Category(name="Feature", color="#3B82F6", project_id=project.id)
    db.add_all([cat_bug, cat_feature])

    task1 = Task(
        title="Fix login bug",
        description="Users cannot log in with special characters",
        status=TaskStatus.todo,
        priority=5,
        project_id=project.id,
        category_id=cat_bug.id,
        assignee_id=member.id,
        created_by=owner.id,
    )
    task2 = Task(
        title="Add dark mode",
        description="Implement dark mode toggle",
        status=TaskStatus.in_progress,
        priority=3,
        project_id=project.id,
        category_id=cat_feature.id,
        assignee_id=member.id,
        created_by=owner.id,
    )
    task3 = Task(
        title="Update docs",
        status=TaskStatus.done,
        priority=1,
        project_id=project.id,
        created_by=owner.id,
    )
    task4 = Task(
        title="Low priority todo",
        status=TaskStatus.todo,
        priority=0,
        project_id=project.id,
        created_by=owner.id,
    )
    db.add_all([task1, task2, task3, task4])
    await db.flush()

    from app.models.subtask import Subtask

    st1 = Subtask(title="Write tests", task_id=task2.id)
    st2 = Subtask(title="Design UI", done=True, task_id=task2.id)
    db.add_all([st1, st2])

    await db.commit()

    return {
        "owner": owner,
        "member": member,
        "viewer": viewer,
        "project": project,
        "cat_bug": cat_bug,
        "cat_feature": cat_feature,
        "tasks": [task1, task2, task3, task4],
        "subtasks": [st1, st2],
    }
