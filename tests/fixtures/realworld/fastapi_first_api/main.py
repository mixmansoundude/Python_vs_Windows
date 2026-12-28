from fastapi import FastAPI

app = FastAPI()
pets = {1: "Rex", 2: "Tom"}


@app.get("/")
def home():
    return {"pets": len(pets)}


@app.get("/pets/{pet_id}")
def pet(pet_id: int):
    return {"name": pets.get(pet_id, "nobody")}
