from datetime import timedelta
from sqlalchemy import select, func, case
from app.models import Project, Source, Post, Comment, Lead, CommentAnalysis, now
from app.services.leads import LeadService


class DashboardService(LeadService):
    def overview(self, workspace_id=None, days=14):
        projects = select(Project.id).where(
            Project.workspace_id.in_(self.repo.workspaces(self.user.id))
        )
        if workspace_id:
            self.workspace(workspace_id)
            projects = projects.where(Project.workspace_id == workspace_id)
        sources = select(Source.id).where(Source.project_id.in_(projects))
        posts = select(Post.id).where(Post.source_id.in_(sources))
        comments = select(Comment.id).where(Comment.post_id.in_(posts))
        total_comments = self.db.scalar(
            select(func.count()).select_from(Comment).where(Comment.id.in_(comments))
        )
        processed = self.db.scalar(
            select(func.count())
            .select_from(Comment)
            .where(Comment.id.in_(comments), Comment.processing_status == "PROCESSED")
        )
        total, average = self.db.execute(
            select(func.count(Lead.id), func.avg(Lead.lead_score)).where(
                Lead.project_id.in_(projects)
            )
        ).one()
        temperatures = dict(
            self.db.execute(
                select(Lead.temperature, func.count())
                .where(Lead.project_id.in_(projects))
                .group_by(Lead.temperature)
            ).all()
        )
        start = (now() - timedelta(days=days - 1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        dates = self.db.execute(
            select(
                func.date(Lead.created_at),
                func.count(),
                func.sum(case((Lead.temperature == "HOT", 1), else_=0)),
            )
            .where(Lead.project_id.in_(projects), Lead.created_at >= start)
            .group_by(func.date(Lead.created_at))
        ).all()
        by_date = {str(d): (count, hot) for d, count, hot in dates}
        series = [
            {
                "date": (start + timedelta(days=i)).date().isoformat(),
                "total": by_date.get((start + timedelta(days=i)).date().isoformat(), (0, 0))[0],
                "hot": by_date.get((start + timedelta(days=i)).date().isoformat(), (0, 0))[1],
            }
            for i in range(days)
        ]
        by_source = self.db.execute(
            select(Source.name, func.count(Lead.id))
            .join(Post, Post.source_id == Source.id)
            .join(Comment, Comment.post_id == Post.id)
            .join(Lead, Lead.comment_id == Comment.id)
            .where(Lead.project_id.in_(projects))
            .group_by(Source.id, Source.name)
        ).all()
        by_intent = self.db.execute(
            select(CommentAnalysis.intent, func.count(Lead.id))
            .join(Lead, Lead.comment_id == CommentAnalysis.comment_id)
            .where(Lead.project_id.in_(projects))
            .group_by(CommentAnalysis.intent)
        ).all()
        recent = self.db.scalars(
            select(Lead)
            .where(Lead.project_id.in_(projects), Lead.temperature == "HOT")
            .order_by(Lead.created_at.desc())
            .limit(5)
        )
        return {
            "total_comments": total_comments,
            "processed_comments": processed,
            "total_leads": total,
            "hot_leads": temperatures.get("HOT", 0),
            "warm_leads": temperatures.get("WARM", 0),
            "cold_leads": temperatures.get("COLD", 0),
            "average_score": round(average or 0, 1),
            "lead_rate": round(total / processed * 100, 2) if processed else 0,
            "by_date": series,
            "by_source": [{"name": n, "count": c} for n, c in by_source],
            "by_intent": [{"name": n, "count": c} for n, c in by_intent],
            "by_temperature": temperatures,
            "recent_hot_leads": [self.data(l) for l in recent],
            "active_sources": self.db.scalar(
                select(func.count())
                .select_from(Source)
                .where(Source.id.in_(sources), Source.status == "ACTIVE")
            ),
            "failed_comments": self.db.scalar(
                select(func.count())
                .select_from(Comment)
                .where(Comment.id.in_(comments), Comment.processing_status == "FAILED")
            ),
        }
