from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.jobs.repositories.jobs import JobRepository
from app.modules.jobs.schemas.jobs import JobOfferCreate, JobOfferUpdate

BANGLADESH_TZ = ZoneInfo("Asia/Dhaka")


class JobService:
    def __init__(self, repository: JobRepository):
        self.repository = repository

    async def create_job(self, job_data: JobOfferCreate, managed_by: int):
        job = await self.repository.create({
            **job_data.model_dump(),
            "managed_by": managed_by,
            "status": "Draft",
        })
        await self.repository.session.commit()
        return job

    async def get_job(self, job_id: int):
        job = await self.repository.get_by_id(job_id)

        if not job:
            raise NotFoundError("Job", str(job_id))

        return job

    async def get_jobs(
        self,
        search: str | None = None,
        country: str | None = None,
        job_status: str | None = None,
    ):
        return await self.repository.get_all(
            search=search,
            country=country,
            status=job_status,
        )

    async def update_job(self, job_id: int, job_data: JobOfferUpdate):
        job = await self.get_job(job_id)

        updated_job = await self.repository.update(
            job,
            job_data.model_dump(exclude_unset=True),
        )

        await self.repository.session.commit()
        return updated_job

    async def delete_job(self, job_id: int):
        job = await self.get_job(job_id)
        await self.repository.delete(job)
        await self.repository.session.commit()

    async def publish_job(self, job_id: int):
        job = await self.get_job(job_id)

        if job.status == "Expired":
            raise ConflictError(
                "Job",
                f"{job_id} is expired and cannot be published",
            )

        today = datetime.now(BANGLADESH_TZ).date()

        if job.application_deadline and job.application_deadline < today:
            raise ConflictError(
                "Job",
                f"{job_id} cannot be published because its deadline has passed",
            )

        job.status = "Published"

        await self.repository.session.commit()
        return job

    async def unpublish_job(self, job_id: int):
        job = await self.get_job(job_id)

        if job.status == "Expired":
            raise ConflictError(
                "Job",
                f"{job_id} is expired and cannot be unpublished",
            )

        job.status = "Draft"

        await self.repository.session.commit()
        return job

    async def expire_job(self, job_id: int):
        job = await self.get_job(job_id)
        today = datetime.now(BANGLADESH_TZ).date()

        if job.application_deadline is None or job.application_deadline >= today:
            raise ConflictError(
                "Job",
                f"{job_id} cannot be expired because its deadline has not passed",
            )

        job.status = "Expired"

        await self.repository.session.commit()
        return job

    async def get_public_jobs(
        self,
        search: str | None = None,
        country: str | None = None,
    ):
        return await self.repository.get_all(
            search=search,
            country=country,
            status="Published",
        )

    async def get_public_job(self, job_id: int):
        job = await self.repository.get_by_id(job_id)

        if not job or job.status != "Published":
            raise NotFoundError("Published Job", str(job_id))

        return job
