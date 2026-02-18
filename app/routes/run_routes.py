from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.run import Run
from app.models.artifact import Artifact
from app.models.log import Log
from app.schemas.artifact_schema import ArtifactCallback
from app.schemas.run_schema import RunCreate
from app.schemas.feedback_schema import FeedbackRequest
from app.services.agent_service import call_requirements_agent
from app.services.orchestrator import NEXT_STAGE

router = APIRouter()

@router.get("/runs")
def get_runs(db: Session = Depends(get_db)):

    runs = db.query(Run).order_by(Run.created_at.desc()).all()

    result = []

    for run in runs:
        result.append({
            "id": str(run.id),
            "domain": run.domain,
            "status": run.status,
            "created_at": run.created_at
        })

    return {
        "runs": result
    }

@router.post("/runs")
def create_run(payload: RunCreate, db: Session = Depends(get_db)):

    # Crea Run
    new_run = Run(
        domain=payload.domain,
        status="CREATED"
    )

    db.add(new_run)
    db.commit()
    db.refresh(new_run)

    # Guarda el brief como artifact inicial
    artifact = Artifact(
        run_id=new_run.id,
        artifact_type="brief",
        version=1,
        content=payload.brief,
        created_by_agent="system"
    )

    db.add(artifact)

    # Crea el log
    log = Log(
        run_id=new_run.id,
        agent_name="system",
        action="RUN_CREATED",
        input_snapshot=payload.brief,
        output_snapshot={"status": "CREATED"}
    )

    db.add(log)
    db.commit()

    # Llama al agente requirements
    # agent_response = call_requirements_agent(
    #     str(new_run.id),
    #     payload.brief
    # )

    # Guarda artifact generado
    requirements_artifact = Artifact(
        run_id=new_run.id,
        artifact_type="requirements",
        version=1,
        #content=agent_response["artifact"],
        created_by_agent="requirements_agent"
    )

    db.add(requirements_artifact)

    # Actualizar status
    new_run.status = "WAITING_REQUIREMENTS_APPROVAL"

    # Guarda log del agente
    log_agent = Log(
        run_id=new_run.id,
        agent_name="requirements_agent",
        action="ARTIFACT_GENERATED",
        input_snapshot=payload.brief,
        #output_snapshot=agent_response
    )

    db.add(log_agent)
    db.commit()

    return {
        "run_id": str(new_run.id),
        "status": new_run.status
    }

@router.get("/runs/{run_id}/approve")
def approve_stage(run_id: str, db: Session = Depends(get_db)):

    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    current_status = run.status
    
    if run.status not in NEXT_STAGE:
        raise HTTPException(status_code=400, detail="Run cannot be approved in current state")

    next_status = NEXT_STAGE[current_status]

    run.status = next_status
    db.commit()

    return {
        "run_id": str(run.id),
        "new_status": next_status
    }

@router.post("/runs/{run_id}/artifacts")
def receive_artifact(
    run_id: str,
    payload: ArtifactCallback,
    db: Session = Depends(get_db)
):
    # 🔹 Verificar run
    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    # 🔹 Determinar artifact content
    artifact_content = payload.artifact if payload.artifact else payload.dict()

    # 🔹 Determinar tipo
    artifact_type = payload.artifact_type if payload.artifact_type else "unknown"

    # 🔹 Determinar versión
    last_version = (
        db.query(Artifact)
        .filter(
            Artifact.run_id == run_id,
            Artifact.artifact_type == artifact_type
        )
        .order_by(Artifact.version.desc())
        .first()
    )

    next_version = 1 if not last_version else last_version.version + 1

    # 🔹 Guardar artifact
    new_artifact = Artifact(
        run_id=run_id,
        artifact_type=artifact_type,
        version=next_version,
        content=artifact_content,
        created_by_agent=artifact_type
    )

    db.add(new_artifact)

    # 🔹 Guardar log
    log = Log(
        run_id=run_id,
        agent_name=artifact_type,
        action="ARTIFACT_RECEIVED",
        input_snapshot=None,
        output_snapshot=payload.dict()
    )

    db.add(log)

    # 🔹 Actualizar estado automáticamente según tipo
    STATUS_BY_ARTIFACT = {
        "requirements": "WAITING_REQUIREMENTS_APPROVAL",
        "inception": "WAITING_INCEPTION_APPROVAL",
        "agile": "WAITING_USER_STORIES_APPROVAL",
        "design": "WAITING_DESIGN_APPROVAL",
        "qa": "WAITING_QA_APPROVAL",
        "pseudocode": "WAITING_PSEUDOCODE_APPROVAL",
    }

    if artifact_type in STATUS_BY_ARTIFACT:
        run.status = STATUS_BY_ARTIFACT[artifact_type]

    db.commit()

    return {
        "message": "Artifact stored successfully",
        "run_id": run_id,
        "artifact_type": artifact_type,
        "version": next_version,
        "status": run.status
    }

@router.post("/runs/{run_id}/feedback")
def send_feedback(
    run_id: str,
    payload: FeedbackRequest,
    db: Session = Depends(get_db)
):

    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    # 🔹 Buscar último artifact del tipo
    last_artifact = (
        db.query(Artifact)
        .filter(
            Artifact.run_id == run_id,
            Artifact.artifact_type == payload.artifact_type
        )
        .order_by(Artifact.version.desc())
        .first()
    )

    if not last_artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")

    # 🔹 Crear nueva versión con feedback
    new_version = last_artifact.version + 1

    new_artifact = Artifact(
        run_id=run_id,
        artifact_type=payload.artifact_type,
        version=new_version,
        content=payload.feedback,
        created_by_agent="human_feedback"
    )

    db.add(new_artifact)

    # 🔹 Log
    log = Log(
        run_id=run_id,
        agent_name="human_feedback",
        action="FEEDBACK_APPLIED",
        input_snapshot=last_artifact.content,
        output_snapshot=payload.feedback
    )

    db.add(log)
    db.commit()

    return {
        "message": "Feedback stored",
        "run_id": run_id,
        "artifact_type": payload.artifact_type,
        "version": new_version
    }

@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: str, db: Session = Depends(get_db)):

    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    # 🔹 Cambiar estado
    run.status = "CANCELLED"

    # 🔹 Log de auditoría
    log = Log(
        run_id=run.id,
        agent_name="system",
        action="RUN_CANCELLED",
        input_snapshot=None,
        output_snapshot={"status": "CANCELLED"}
    )

    db.add(log)
    db.commit()

    return {
        "message": "Run cancelled successfully",
        "run_id": run_id,
        "status": "CANCELLED"
    }

@router.get("/runs/{run_id}/artifacts")
def get_artifacts(run_id: str, db: Session = Depends(get_db)):

    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    artifacts = (
        db.query(Artifact)
        .filter(Artifact.run_id == run_id)
        .order_by(Artifact.created_at.asc())
        .all()
    )

    result = []

    for art in artifacts:
        result.append({
            "id": str(art.id),
            "artifact_type": art.artifact_type,
            "version": art.version,
            "content": art.content,
            "created_by_agent": art.created_by_agent,
            "created_at": art.created_at
        })

    return {
        "run_id": run_id,
        "artifacts": result
    }

@router.get("/runs/{run_id}/logs")
def get_logs(run_id: str, db: Session = Depends(get_db)):

    run = db.query(Run).filter(Run.id == run_id).first()

    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    logs = (
        db.query(Log)
        .filter(Log.run_id == run_id)
        .order_by(Log.timestamp.asc())
        .all()
    )

    result = []

    for log in logs:
        result.append({
            "id": str(log.id),
            "agent_name": log.agent_name,
            "action": log.action,
            "input_snapshot": log.input_snapshot,
            "output_snapshot": log.output_snapshot,
            "timestamp": log.timestamp
        })

    return {
        "run_id": run_id,
        "logs": result
    }
