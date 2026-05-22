from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.features.tasks.models import Task
from app.features.tasks.schemas import TaskCreate, TaskUpdate, TaskApproveReject


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _manager_allowed_assignees(self, manager_id: uuid.UUID) -> set[uuid.UUID]:
        from app.features.users.models import UserAccount

        allowed: set[uuid.UUID] = {manager_id}
        allowed |= {
            x[0]
            for x in self.db.query(UserAccount.fld_id)
            .filter(
                UserAccount.fld_manager_id == manager_id,
                UserAccount.fld_is_deleted.is_(False),
            )
            .all()
        }
        return allowed

    def list(
        self,
        assigned_to: str | None = None,
        status: str | None = None,
        created_by: str | None = None,
        assigned_to_ids: list[str] | None = None,
        sort_by: str | None = None,
        sort_order: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """Return enriched dicts in a single joined query — no N+1."""
        from app.features.users.models import UserAccount
        from app.features.jobs.models import Job

        q = (
            self.db.query(Task, UserAccount, Job)
            .outerjoin(UserAccount, UserAccount.fld_id == Task.fld_assigned_to)
            .outerjoin(Job, Job.fld_id == Task.fld_related_job_id)
        )
        if assigned_to:
            q = q.filter(Task.fld_assigned_to == uuid.UUID(assigned_to))
        if assigned_to_ids is not None:
            if len(assigned_to_ids) == 0:
                return [], 0
            q = q.filter(Task.fld_assigned_to.in_([uuid.UUID(x) for x in assigned_to_ids]))
        if status:
            q = q.filter(Task.fld_status == status)
        if created_by:
            q = q.filter(Task.fld_created_by == uuid.UUID(created_by))

        total = q.count()

        allowed_sort = {
            "fld_created_at": Task.fld_created_at,
            "fld_title": Task.fld_title,
            "fld_task_type": Task.fld_task_type,
            "fld_priority": Task.fld_priority,
            "fld_status": Task.fld_status,
            "fld_due_date": Task.fld_due_date,
            "fld_updated_at": Task.fld_updated_at,
        }
        sort_key = (sort_by or "fld_created_at").strip()
        if sort_key not in allowed_sort:
            sort_key = "fld_created_at"
        order = (sort_order or "desc").strip().lower()
        desc_order = order != "asc"
        col = allowed_sort[sort_key]
        order_expr = col.desc() if desc_order else col.asc()

        rows = (
            q.order_by(order_expr, Task.fld_created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        result = []
        for task, user, job in rows:
            assigned_to_name = None
            assigned_to_profile_picture = None
            if user:
                assigned_to_name = f"{user.fld_firstname or ''} {user.fld_lastname or ''}".strip() or None
                assigned_to_profile_picture = user.fld_profile_picture
            result.append({
                "fld_id": task.fld_id,
                "fld_title": task.fld_title,
                "fld_description": task.fld_description,
                "fld_task_type": task.fld_task_type,
                "fld_assigned_to": task.fld_assigned_to,
                "fld_related_job_id": task.fld_related_job_id,
                "fld_related_candidate_id": task.fld_related_candidate_id,
                "fld_due_date": task.fld_due_date,
                "fld_priority": task.fld_priority,
                "fld_status": task.fld_status,
                "fld_approval_required": task.fld_approval_required,
                "fld_approved_by": task.fld_approved_by,
                "fld_approval_notes": task.fld_approval_notes,
                "fld_created_by": task.fld_created_by,
                "fld_created_at": task.fld_created_at,
                "fld_updated_at": task.fld_updated_at,
                "assigned_to_name": assigned_to_name,
                "assigned_to_profile_picture": assigned_to_profile_picture,
                "related_job_title": job.fld_job_title if job else None,
            })
        return result, total

    def get(self, task_id: str) -> Task | None:
        return self.db.query(Task).filter(Task.fld_id == uuid.UUID(task_id)).first()

    def create(self, data: TaskCreate) -> Task:
        task = Task(
            fld_title=data.fld_title,
            fld_description=data.fld_description,
            fld_task_type=data.fld_task_type,
            fld_assigned_to=data.fld_assigned_to,
            fld_related_job_id=data.fld_related_job_id,
            fld_related_candidate_id=data.fld_related_candidate_id,
            fld_due_date=data.fld_due_date,
            fld_priority=data.fld_priority or "Medium",
            fld_status=data.fld_status or "Pending",
            fld_approval_required=data.fld_approval_required,
            fld_created_by=data.fld_created_by,
        )
        self.db.add(task)
        self.db.flush()
        try:
            from app.features.notifications.service import NotificationService
            from app.features.users.models import UserAccount

            ns = NotificationService(self.db)
            tid = str(task.fld_id)
            link = f"/tasks?focus={tid}"
            title = (data.fld_title or "Task")[:120]
            if data.fld_assigned_to and data.fld_created_by and data.fld_assigned_to != data.fld_created_by:
                ns.emit(
                    user_id=data.fld_assigned_to,
                    notif_type="task_assigned",
                    title=f"Task assigned: {title}",
                    message=data.fld_description[:500] if data.fld_description else None,
                    entity="task",
                    entity_id=tid,
                    link=link,
                )
            if data.fld_approval_required and data.fld_assigned_to:
                recipients: set[uuid.UUID] = set(NotificationService.admin_user_ids(self.db))
                assignee = self.db.query(UserAccount).filter(UserAccount.fld_id == data.fld_assigned_to).first()
                if assignee and assignee.fld_manager_id:
                    recipients.add(assignee.fld_manager_id)
                if recipients:
                    assignee_name = None
                    if assignee:
                        assignee_name = f"{assignee.fld_firstname or ''} {assignee.fld_lastname or ''}".strip()
                    approval_msg = f"Assignee: {assignee_name}" if assignee_name else "Approval required"
                    if data.fld_due_date:
                        approval_msg = f"{approval_msg} · Due {data.fld_due_date.strftime('%d %b %Y')}"
                    ns.emit_bulk(
                        list(recipients),
                        notif_type="task_approval_requested",
                        title=f"Approval requested: {title}",
                        message=approval_msg[:200],
                        entity="task",
                        entity_id=tid,
                        link=link,
                    )
        except Exception:
            pass
        self.db.commit()
        self.db.refresh(task)
        return task

    def update(self, task_id: str, data: TaskUpdate) -> Task | None:
        task = self.get(task_id)
        if not task:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        task.fld_updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(task)
        return task

    def approve(
        self,
        task_id: str,
        *,
        approver_id: uuid.UUID,
        approver_role: str,
        approval_notes: str | None,
    ) -> Task | None:
        task = self.get(task_id)
        if not task:
            return None
        if not task.fld_approval_required:
            raise ValueError("approval_not_required")
        if approver_role == "Manager":
            allowed = self._manager_allowed_assignees(approver_id)
            if task.fld_assigned_to and task.fld_assigned_to not in allowed:
                raise PermissionError("not_in_my_team")
        task.fld_status = "Approved"
        task.fld_approved_by = approver_id
        task.fld_approval_notes = approval_notes
        task.fld_updated_at = datetime.utcnow()
        self.db.flush()
        try:
            from app.features.notifications.service import NotificationService

            ns = NotificationService(self.db)
            tid = str(task.fld_id)
            link = f"/tasks?focus={tid}"
            ttitle = (task.fld_title or "Task")[:120]
            msg = (task.fld_approval_notes or "Approved")[:200]
            for uid in {task.fld_assigned_to, task.fld_created_by}:
                if uid and uid != approver_id:
                    ns.emit(
                        user_id=uid,
                        notif_type="task_approved",
                        title=f"Task approved: {ttitle}",
                        message=msg,
                        entity="task",
                        entity_id=tid,
                        link=link,
                    )
        except Exception:
            pass
        self.db.commit()
        self.db.refresh(task)
        return task

    def reject(
        self,
        task_id: str,
        *,
        approver_id: uuid.UUID,
        approver_role: str,
        approval_notes: str | None,
    ) -> Task | None:
        task = self.get(task_id)
        if not task:
            return None
        if not task.fld_approval_required:
            raise ValueError("approval_not_required")
        if approver_role == "Manager":
            allowed = self._manager_allowed_assignees(approver_id)
            if task.fld_assigned_to and task.fld_assigned_to not in allowed:
                raise PermissionError("not_in_my_team")
        task.fld_status = "Rejected"
        task.fld_approved_by = approver_id
        task.fld_approval_notes = approval_notes
        task.fld_updated_at = datetime.utcnow()
        self.db.flush()
        try:
            from app.features.notifications.service import NotificationService

            ns = NotificationService(self.db)
            tid = str(task.fld_id)
            link = f"/tasks?focus={tid}"
            ttitle = (task.fld_title or "Task")[:120]
            msg = (task.fld_approval_notes or "Rejected")[:200]
            for uid in {task.fld_assigned_to, task.fld_created_by}:
                if uid and uid != approver_id:
                    ns.emit(
                        user_id=uid,
                        notif_type="task_rejected",
                        title=f"Task rejected: {ttitle}",
                        message=msg,
                        entity="task",
                        entity_id=tid,
                        link=link,
                    )
        except Exception:
            pass
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, task_id: str) -> bool:
        task = self.get(task_id)
        if not task:
            return False
        self.db.delete(task)
        self.db.commit()
        return True
