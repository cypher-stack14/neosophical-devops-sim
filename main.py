import os
import time

from fastapi import FastAPI, HTTPException


app = FastAPI(title="Mini DevOps Simulation API")
START_TIME = time.monotonic()


@app.get("/")
def welcome():
    return {"message": "Welcome to the Mini DevOps Simulation API"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "uptime_seconds": round(time.monotonic() - START_TIME, 2),
        "APP_ENV": os.getenv("APP_ENV", "local"),
    }


@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id <= 0:
        raise HTTPException(status_code=400, detail="item_id must be greater than 0")
    return {
        "item_id": item_id,
        "name": f"Dummy Item {item_id}",
        "description": "A sample item for the DevOps simulation",
    }
