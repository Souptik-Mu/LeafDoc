
import secrets

import uvicorn
import cv2 as cv

from PIL import Image
from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
    File,
    Header,
    Depends,
)
from fastapi.responses import JSONResponse, RedirectResponse

import config
from imageProcessor import ImageProcessor
from ml.model import PlantDiseaseModel
from dto.types import (
    PredictionItemDTO,
    PredictionResponseDTO,
    ModelInfoDTO,
    PhotoQualityDTO,
)


class Server:
    def __init__(self):
        self.app = FastAPI(title=config.APP_TITLE)

        self.image_processor = ImageProcessor()
        self.model = PlantDiseaseModel()

        self._configure_routes()

        self.app.add_exception_handler(
            Exception,
            self._defaultExceptionHandler,
        )

    def _configure_routes(self):

        # Root route: redirect browser to Swagger UI
        self.app.add_api_route(
            "/",
            self.root,
            methods=["GET"],
            include_in_schema=False,
        )

        # ML prediction endpoint
        self.app.add_api_route(
            "/ml/predict",
            self.predict,
            methods=["POST"],
        )

        # ML service information
        self.app.add_api_route(
            "/ml",
            self.get,
            methods=["GET"],
        )

        # ML service health check (backend only calls GET)
        self.app.add_api_route(
            "/ml/health",
            self.health,
            methods=["GET"],
        )

    # Redirect root URL to Swagger documentation
    async def root(self):
        return RedirectResponse(url="/docs")

    @staticmethod
    def _defaultExceptionHandler(
        request: Request,
        exc: Exception,
    ) -> Response:
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Something went wrong",
                "type": type(exc).__name__,
                "msg": str(exc),
            },
        )

    @staticmethod
    def _validate_service_key(
        x_ml_service_key: str | None = Header(default=None),
    ):
        if (
            not x_ml_service_key
            or not secrets.compare_digest(x_ml_service_key, config.SERVICE_KEY)
        ):
            raise HTTPException(
                status_code=403,
                detail="Unauthorized access",
            )

    async def predict(
        self,
        file: UploadFile = File(...),
        _: None = Depends(_validate_service_key),
    ) -> Response:

        # Validate file type
        if file.content_type not in config.ALLOWED_TYPES:
            await file.close()
            raise HTTPException(
                status_code=400,
                detail="Only JPEG and PNG images are allowed",
            )

        # Read uploaded image
        data = await file.read()
        await file.close()

        # Validate empty file
        if not data:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty",
            )

        # Validate file size
        if len(data) > config.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image exceeds the 2 MB size limit",
            )

        try:
            # Decode and validate image
            image_bgr = self.image_processor.decode(data)

            image_rgb = cv.cvtColor(
                image_bgr,
                cv.COLOR_BGR2RGB,
            )

            pil_image = Image.fromarray(image_rgb)

            # Run ML prediction
            prediction: list[PredictionItemDTO] = (
                self.model.predict(pil_image)
            )

            model_info = ModelInfoDTO(
                modelName=self.model.MODEL_NAME,
                modelVersion=self.model.MODEL_VERSION,
                inputSize=self.model.INPUT_SIZE,
            )

            photo_quality = PhotoQualityDTO(
                **self.image_processor.assess_quality(image_bgr)
            )

            response_data = PredictionResponseDTO(
                predictionStatus="SUCCESS",
                prediction=prediction,
                modelInfo=model_info,
                photoQuality=photo_quality,
            )

            return JSONResponse(
                status_code=200,
                content=response_data.model_dump(
                    mode="json",
                    by_alias=True,
                ),
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc

    async def health(
        self,
        _: None = Depends(_validate_service_key),
    ) -> dict[str, str]:
        return {
            "service": "LeafDoc ML Service",
            "status": "Connected",
            "authentication": "Valid",
        }

    async def get(self) -> dict[str, str]:
        return {
            "msg": "Hello from ml service.",
            "status": "Connected",
            "authorization": "unknown",
        }

    def start(self) -> None:
     import threading
     import time
     import webbrowser

     def open_browser():
        time.sleep(2)
        webbrowser.open("http://localhost:8000/docs")

     threading.Thread(
        target=open_browser,
        daemon=True,
    ).start()

     uvicorn.run(
        self.app,
        host=config.HOST,
        port=config.PORT,
        log_level=config.LOG_LEVEL,
    )