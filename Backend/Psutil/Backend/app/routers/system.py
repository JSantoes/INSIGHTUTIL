from fastapi import APIRouter
from app.services.monitor import SystemMonitor

router = APIRouter()
monitor = SystemMonitor()

@router.get("/cpu")
def get_cpu_info():
    return monitor.get_cpu_info()

@router.get("/memory")
def get_memory_info():
    return monitor.get_memory_info()

@router.get("/disk")
def get_disk_info():
    return monitor.get_disk_info()

@router.get("/network")
def get_network_info():
    return monitor.get_network_info()

@router.get("/process_count")
def get_process_count():
    return {"process_count": monitor.get_process_count()}