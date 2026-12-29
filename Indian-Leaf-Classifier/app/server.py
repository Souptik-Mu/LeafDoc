
import os
import threading
import time

import cv2 as cv
import uvicorn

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

from app import config
from app.imageProcessor import ImageProcessor
from app.ml.model import IndianLeafModel

from app.dto.types import (
    PredictionResponseDTO,
    ModelInfoDTO,
)


class Server:

    SUPPORTED_SPECIES = {
        "Guava",
        "Hibiscus",
        "Mango",
        "Marigold",
        "Rose",
    }

    def __init__(self):
        self.app = FastAPI(title=config.APP_TITLE)
        self.image_processor = ImageProcessor()
        self.model = IndianLeafModel()

        self._configure_routes()

        self.app.add_exception_handler(
            Exception,
            self._default_exception_handler,
        )

    def _configure_routes(self):
        self.app.add_api_route(
            "/",
            self.root,
            methods=["GET"],
            include_in_schema=False,
        )

        self.app.add_api_route(
            "/ml/predict",
            self.predict,
            methods=["POST"],
        )

        self.app.add_api_route(
            "/ml",
            self.get,
            methods=["GET"],
        )

        self.app.add_api_route(
            "/ml/health",
            self.health,
            methods=["GET"],
        )

    async def root(self):
        return RedirectResponse(url="/docs")

    @staticmethod
    def _default_exception_handler(
        request: Request,
        exc: Exception,
    ) -> Response:
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error. Please try again later."
            },
        )

    @staticmethod
    def _validate_service_key(
        x_indian_leaf_service_key: str = Header(
            ...,
            alias="x-indian-leaf-service-key",
        ),
    ):
        if x_indian_leaf_service_key != config.SERVICE_KEY:
            raise HTTPException(
                status_code=403,
                detail="Unauthorized access",
            )

    @staticmethod
    def _validate_image_signature(data: bytes, content_type: str):
        is_jpeg = data.startswith(b"\xff\xd8\xff")
        is_png = data.startswith(b"\x89PNG\r\n\x1a\n")

        if content_type == "image/jpeg" and not is_jpeg:
            raise HTTPException(
                status_code=400,
                detail="File content is not a valid JPEG image",
            )

        if content_type == "image/png" and not is_png:
            raise HTTPException(
                status_code=400,
                detail="File content is not a valid PNG image",
            )

        if not (is_jpeg or is_png):
            raise HTTPException(
                status_code=400,
                detail="Unsupported or invalid image content",
            )

    def _validate_prediction(self, predictions):
        if not predictions:
            raise HTTPException(
                status_code=422,
                detail="No valid prediction could be generated",
            )

        top_prediction = predictions[0]

        class_label = top_prediction.class_label
        confidence = top_prediction.score

        if "___" not in class_label:
            raise HTTPException(
                status_code=422,
                detail="Invalid model class label",
            )

        species = class_label.split("___", 1)[0]

        if species not in self.SUPPORTED_SPECIES:
            raise HTTPException(
                status_code=422,
                detail="Unsupported plant species",
            )

        if confidence < self.MIN_CONFIDENCE:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Prediction confidence is too low. "
                    "Upload a clearer image of a supported leaf."
                ),
            )

    async def predict(
        self,
        file: UploadFile = File(...),
        _: None = Depends(_validate_service_key),
    ):
        try:
            if file.content_type not in config.ALLOWED_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail="Only JPEG and PNG images are allowed",
                )

            data = await file.read(config.MAX_FILE_SIZE + 1)

            if not data:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded file is empty",
                )

            if len(data) > config.MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="Image exceeds the 2 MB size limit",
                )

            self._validate_image_signature(
                data,
                file.content_type,
            )

            image_bgr = self.image_processor.decode(data)

            image_rgb = cv.cvtColor(
                image_bgr,
                cv.COLOR_BGR2RGB,
            )

            pil_image = Image.fromarray(image_rgb)

            predictions = self.model.predict(pil_image)

            model_info = ModelInfoDTO(
                modelName=self.model.MODEL_NAME,
                modelVersion=self.model.MODEL_VERSION,
                inputSize=self.model.INPUT_SIZE,
                numClasses=len(self.model.class_names),
            )

            response_data = PredictionResponseDTO(
                predictionStatus="SUCCESS",
                prediction=predictions,
                modelInfo=model_info,
            )

            return JSONResponse(
                status_code=200,
                content=response_data.model_dump(
                    mode="json",
                    by_alias=True,
                ),
            )

        except HTTPException:
            raise

        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc

        finally:
            await file.close()

    async def health(
        self,
        _: None = Depends(_validate_service_key),
    ):
        return {
            "service": config.APP_TITLE,
            "status": "Connected",
            "authentication": "Valid",
            "model": self.model.MODEL_NAME,
            "version": self.model.MODEL_VERSION,
            "classes": len(self.model.class_names),
            "supportedSpecies": sorted(self.SUPPORTED_SPECIES),
        }

    async def get(self):
        return {
            "msg": "Hello from Indian Leaf ML Service.",
            "status": "Connected",
        }

    def start(self):

        def open_browser():
            time.sleep(3)
            os.startfile(
                "http://localhost:" + str(config.PORT) + "/docs"
            )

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
