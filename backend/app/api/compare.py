from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from app.models.models import CompareOnlyEscapeResponse
from app.services.env_compare_service import EnvCompareService

router = APIRouter()


@router.post("/only-escape", response_model=CompareOnlyEscapeResponse)
async def compare_only_escape_post(
    lambda_name: str = Query(..., description="Nombre exacto de la lambda, ej: ApiLambdaActivarPrePagoGet"),
    ci_file: UploadFile = File(...),
    cd_file: UploadFile = File(...),
    aws_file: UploadFile = File(...),
    credencialsbd_file: UploadFile = File(None),
):
    service = EnvCompareService()
    ci_text = (await ci_file.read()).decode("utf-8", errors="replace")
    cd_text = (await cd_file.read()).decode("utf-8", errors="replace")
    aws_text = (await aws_file.read()).decode("utf-8", errors="replace")
    cred_text = (await credencialsbd_file.read()).decode("utf-8", errors="replace") if credencialsbd_file else ""

    return service.compare_only_escape(
        lambda_name=lambda_name,
        ci_text=ci_text,
        cd_text=cd_text,
        aws_text=aws_text,
        credencialsbd_text=cred_text,
    )


@router.get("/only-escape", response_model=CompareOnlyEscapeResponse)
def compare_only_escape_get(
    lambda_name: str = Query(..., description="Nombre exacto de la lambda, ej: ApiLambdaActivarPrePagoGet"),
    ci_path: str = Query(".env.azure.ci"),
    cd_path: str = Query(".env.azure.cd"),
    aws_path: str = Query(".env.aws"),
    credencialsbd_path: str = Query(".env.credencialsbd"),
):
    """
    Este GET es para tu caso de 'dejo los archivos en una carpeta del proyecto'.
    Pones esos 4 archivos al lado de donde corres uvicorn (o ajustas paths).
    """
    service = EnvCompareService()

    try:
        with open(ci_path, "r", encoding="utf-8", errors="replace") as f:
            ci_text = f.read()
        with open(cd_path, "r", encoding="utf-8", errors="replace") as f:
            cd_text = f.read()
        with open(aws_path, "r", encoding="utf-8", errors="replace") as f:
            aws_text = f.read()
        try:
            with open(credencialsbd_path, "r", encoding="utf-8", errors="replace") as f:
                cred_text = f.read()
        except FileNotFoundError:
            cred_text = ""
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=f"Archivo no encontrado: {str(e)}")

    return service.compare_only_escape(
        lambda_name=lambda_name,
        ci_text=ci_text,
        cd_text=cd_text,
        aws_text=aws_text,
        credencialsbd_text=cred_text,
    )
