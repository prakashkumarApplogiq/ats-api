from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.types import ASGIApp

from app.core.config import settings
from app.features.auth.api import router as auth_router
from app.features.audit.api import router as audit_router
from app.features.candidates.api import router as candidates_router
from app.features.companies.api import router as companies_router
from app.features.jobs.api import router as jobs_router
from app.features.search.api import router as search_router
from app.features.hr.api import router as hr_router
from app.features.analytics.api import router as analytics_router
from app.features.users.api import router as users_router
from app.features.roles.api import router as roles_router
from app.features.profile.api import router as profile_router
from app.features.common.api import router as common_router
from app.features.recruiter.api import router as recruiter_router
from app.features.saved_searches.api import router as saved_searches_router
from app.features.settings.api import router as settings_router
from app.features.interviews.api import router as interviews_router
from app.features.tasks.api import router as tasks_router
from app.features.requisitions.api import router as requisitions_router
from app.features.notifications.api import router as notifications_router
from app.features.reports.api import router as reports_router


def _with_cors(app: ASGIApp) -> ASGIApp:
    return CORSMiddleware(
        app,
        allow_origins=settings.cors_origins_list(),
        allow_origin_regex=settings.cors_allow_origin_regex_effective(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    # Inline DB overrides migrations
    from sqlalchemy import text
    from app.shared.db import engine
    try:
        with engine.connect() as conn:
            # 1. fld_permission_overrides
            try:
                if "sqlite" in engine.url.drivername:
                    conn.execute(text("ALTER TABLE tbl_users ADD COLUMN fld_permission_overrides JSON DEFAULT '{}';"))
                else:
                    conn.execute(text("ALTER TABLE tbl_users ADD COLUMN IF NOT EXISTS fld_permission_overrides JSONB DEFAULT '{}'::jsonb NOT NULL;"))
                conn.commit()
            except Exception as e:
                if "duplicate" not in str(e).lower() and "already exists" not in str(e).lower():
                    print("Error adding fld_permission_overrides:", e)

            # 2. fld_job_access_overrides
            try:
                if "sqlite" in engine.url.drivername:
                    conn.execute(text("ALTER TABLE tbl_users ADD COLUMN fld_job_access_overrides JSON DEFAULT '{}';"))
                else:
                    conn.execute(text("ALTER TABLE tbl_users ADD COLUMN IF NOT EXISTS fld_job_access_overrides JSONB DEFAULT '{}'::jsonb NOT NULL;"))
                conn.commit()
            except Exception as e:
                if "duplicate" not in str(e).lower() and "already exists" not in str(e).lower():
                    print("Error adding fld_job_access_overrides:", e)
            print("Inline database migrations completed.")
    except Exception as e:
        print("Inline database migrations wrapper failed:", e)

    # Static uploads (local dev / mock assets)
    uploads_dir = os.path.join(os.getcwd(), "uploads")
    if os.path.isdir(uploads_dir):
        app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    app.include_router(auth_router, prefix=f"{settings.api_v1_prefix}/auth", tags=["auth"])
    app.include_router(audit_router, prefix=f"{settings.api_v1_prefix}/audit", tags=["audit"])
    app.include_router(search_router, prefix=f"{settings.api_v1_prefix}/search", tags=["search"])
    app.include_router(
        saved_searches_router, prefix=f"{settings.api_v1_prefix}/search/saved", tags=["saved-searches"]
    )
    app.include_router(hr_router, prefix=f"{settings.api_v1_prefix}/hr", tags=["hr"])
    app.include_router(analytics_router, prefix=f"{settings.api_v1_prefix}/analytics", tags=["analytics"])
    app.include_router(
        candidates_router, prefix=f"{settings.api_v1_prefix}/candidates", tags=["candidates"]
    )
    app.include_router(companies_router, prefix=f"{settings.api_v1_prefix}/companies", tags=["companies"])
    app.include_router(jobs_router, prefix=f"{settings.api_v1_prefix}/jobs", tags=["jobs"])
    app.include_router(users_router, prefix=f"{settings.api_v1_prefix}/users", tags=["users"])
    app.include_router(roles_router, prefix=f"{settings.api_v1_prefix}/roles", tags=["roles"])
    app.include_router(profile_router, prefix=f"{settings.api_v1_prefix}/profile", tags=["profile"])
    app.include_router(common_router, prefix=f"{settings.api_v1_prefix}", tags=["common"])
    app.include_router(recruiter_router, prefix=f"{settings.api_v1_prefix}/recruiter", tags=["recruiter"])
    app.include_router(settings_router, prefix=f"{settings.api_v1_prefix}/settings", tags=["settings"])
    app.include_router(interviews_router, prefix=f"{settings.api_v1_prefix}/interviews", tags=["interviews"])
    app.include_router(tasks_router, prefix=f"{settings.api_v1_prefix}/tasks", tags=["tasks"])
    app.include_router(requisitions_router, prefix=f"{settings.api_v1_prefix}/requisitions", tags=["requisitions"])
    app.include_router(notifications_router, prefix=f"{settings.api_v1_prefix}/notifications", tags=["notifications"])
    app.include_router(reports_router, prefix=f"{settings.api_v1_prefix}/reports", tags=["reports"])
    return app


app = _with_cors(create_app())
