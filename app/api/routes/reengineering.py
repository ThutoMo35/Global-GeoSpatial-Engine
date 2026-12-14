from fastapi import APIRouter
from app.services.reengineering import cycle_blueprint

router=APIRouter(prefix="/reengineering",tags=["re-engineering"])

@router.get("/cycle")
def get_cycle():
 return cycle_blueprint()
