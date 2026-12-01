from pathlib import Path as FilePath
from typing import Optional
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field
from bd.database import Base, Session, engine
from models.movie import Movie as ModelMovie
from user_jwt import createToken, validateToken
app = FastAPI(
    title="Aprendiendo FastAPi",
    description="Una api en los primeros pasos",
    version="0.0.1",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)


class User(BaseModel):
    email: str
    password: str


class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(default="Titulo de la pelicula", min_length=3, max_length=60)
    overview: str = Field(default="Descripcion de la pelicula", min_length=3, max_length=100)
    year: int = Field(default=2023)
    rating: float = Field(default=5.0, ge=1, le=10)
    category: str = Field(default="Aqui va la categoria", min_length=3, max_length=50)


class BearerJWT(HTTPBearer):
    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        data = validateToken(auth.credentials)
        if data["email"] != "briandevita16@gmail.com":
            raise HTTPException(status_code=403, detail="Credenciales incorrectas")


@app.post("/login", tags=["authentication"])
def login(user: User):
    if user.email == "briandevita16@gmail.com" and user.password == "123":
        token: str = createToken(user.model_dump())
        return JSONResponse(status_code=200, content=token)
    return JSONResponse(status_code=401, content={"message": "Credenciales invalidas"})


@app.get("/", tags=["inicio"])
def read_root():
    frontend_index = FilePath(__file__).parent / "frontend" / "index.html"
    return FileResponse(frontend_index)


@app.get("/movies", tags=["Movies"], dependencies=[Depends(BearerJWT())])
def get_movies():
    db = Session()
    try:
        data = db.query(ModelMovie).all()
        return JSONResponse(content=jsonable_encoder(data))
    finally:
        db.close()


@app.get("/movies/category", tags=["Movies"])
def get_movies_by_category(category: str = Query(min_length=3, max_length=15)):
    db = Session()
    try:
        data = db.query(ModelMovie).filter(ModelMovie.category == category).all()
        return JSONResponse(content=jsonable_encoder(data))
    finally:
        db.close()


@app.get("/movies/{id}", tags=["Movies"], status_code=200)
def get_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    try:
        data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if not data:
            return JSONResponse(status_code=404, content={"message": "Recurso no encontrado"})
        return JSONResponse(status_code=200, content=jsonable_encoder(data))
    finally:
        db.close()


@app.post("/movies", tags=["Movies"], status_code=201)
def create_movie(movie: Movie):
    db = Session()
    try:
        movie_data = movie.model_dump(exclude={"id"}) if movie.id in (None, 0) else movie.model_dump()
        new_movie = ModelMovie(**movie_data)
        db.add(new_movie)
        db.commit()
        db.refresh(new_movie)
        return JSONResponse(
            status_code=201,
            content={"message": "Se ha cargado una nueva pelicula", "movie": jsonable_encoder(new_movie)},
        )
    finally:
        db.close()


@app.put("/movies/{id}", tags=["Movies"], status_code=200)
def update_movie(id: int, movie: Movie):
    db = Session()
    try:
        item = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if not item:
            return JSONResponse(status_code=404, content={"message": "Recurso no encontrado"})
        item.title = movie.title
        item.overview = movie.overview
        item.year = movie.year
        item.rating = movie.rating
        item.category = movie.category
        db.commit()
        db.refresh(item)
        return JSONResponse(
            status_code=200,
            content={"message": "Pelicula actualizada", "movie": jsonable_encoder(item)},
        )
    finally:
        db.close()


@app.delete("/movies/{id}", tags=["Movies"], status_code=200)
def delete_movie(id: int):
    db = Session()
    try:
        item = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if not item:
            return JSONResponse(status_code=404, content={"message": "Recurso no encontrado"})
        db.delete(item)
        db.commit()
        return JSONResponse(status_code=200, content={"message": "Pelicula eliminada"})
    finally:
        db.close()