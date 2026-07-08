from fastapi import FastAPI, status, HTTPException, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from database import get_db
from models import SmartHomePlanModel
from schemas import SmartHomePlanCreate
from response_utils import build_response

app = FastAPI(title="Smart Home Plans API")


def resolve_error_label(status_code: int) -> str:
    if status_code == status.HTTP_404_NOT_FOUND:
        return "Not Found"
    if status_code == status.HTTP_400_BAD_REQUEST:
        return "Bad Request"
    if status_code == status.HTTP_500_INTERNAL_SERVER_ERROR:
        return "Internal Server Error"
    return "Error"


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=build_response(
            status_code=exc.status_code,
            message=exc.detail,
            error=resolve_error_label(exc.status_code),
            data=None,
            path=str(request.url.path)
        )
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    first_error = exc.errors()[0]
    field_name = first_error["loc"][-1]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=build_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            message=f"Invalid value for field '{field_name}'",
            error="Unprocessable Entity",
            data=None,
            path=str(request.url.path)
        )
    )


@app.post("/smart-home-plans", status_code=status.HTTP_201_CREATED)
def create_plan(payload: SmartHomePlanCreate, request: Request, db: Session = Depends(get_db)):
    new_plan = SmartHomePlanModel(
        plan_code=payload.plan_code,
        plan_name=payload.plan_name,
        device_quantity=payload.device_quantity,
        price=payload.price
    )

    try:
        db.add(new_plan)
        db.commit()
        db.refresh(new_plan)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Plan code already exists")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")

    return build_response(
        status_code=status.HTTP_201_CREATED,
        message="Thêm gói thiết bị thành công",
        error=None,
        data={
            "id": new_plan.id,
            "plan_code": new_plan.plan_code,
            "plan_name": new_plan.plan_name,
            "device_quantity": new_plan.device_quantity,
            "price": new_plan.price
        },
        path=str(request.url.path)
    )


@app.get("/smart-home-plans", status_code=status.HTTP_200_OK)
def get_all_plans(request: Request, db: Session = Depends(get_db)):
    plans = db.query(SmartHomePlanModel).all()

    return build_response(
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách thành công",
        error=None,
        data=[
            {
                "id": plan.id,
                "plan_code": plan.plan_code,
                "plan_name": plan.plan_name,
                "device_quantity": plan.device_quantity,
                "price": plan.price
            }
            for plan in plans
        ],
        path=str(request.url.path)
    )


@app.get("/smart-home-plans/{plan_id}", status_code=status.HTTP_200_OK)
def get_plan_detail(plan_id: int, request: Request, db: Session = Depends(get_db)):
    plan = db.query(SmartHomePlanModel).filter(SmartHomePlanModel.id == plan_id).first()

    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")

    return build_response(
        status_code=status.HTTP_200_OK,
        message="Lấy thông tin chi tiết thành công",
        error=None,
        data={
            "id": plan.id,
            "plan_code": plan.plan_code,
            "plan_name": plan.plan_name,
            "device_quantity": plan.device_quantity,
            "price": plan.price
        },
        path=str(request.url.path)
    )
